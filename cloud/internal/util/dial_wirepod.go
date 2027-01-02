package util

import (
	"context"
	"errors"
	"fmt"
	"net"
	"os"
	"strings"
	"sync"
	"time"

	"github.com/digital-dream-labs/vector-cloud/internal/fsroot"
	"github.com/digital-dream-labs/vector-cloud/internal/log"
)

const (
	podHost = "escapepod.local"
	// where wire-pod was the last time he reached it by name
	podAddressFile = "/data/data/wirepod-last-ip"
	// a good lookup takes well under 0.1 s, a failed one 5 s or more
	podLookupWait = 1500 * time.Millisecond
	podSlow       = time.Second
)

// DialWirePod connects like net.Dialer.DialContext. When the lookup of escapepod.local fails or is
// slow, it uses the address wire-pod had last time. Callers still check the certificate against the
// name, and every other host is dialed as usual.
func DialWirePod(ctx context.Context, network, address string) (net.Conn, error) {
	return wirePodDialer.dial(ctx, network, address)
}

var wirePodDialer = podDialer{
	lookup:  net.DefaultResolver.LookupHost,
	connect: (&net.Dialer{}).DialContext,
	file:    fsroot.RobotPath(podAddressFile),
	wait:    podLookupWait,
}

type podDialer struct {
	lookup  func(ctx context.Context, host string) ([]string, error)
	connect func(ctx context.Context, network, address string) (net.Conn, error)
	file    string
	wait    time.Duration
	mu      sync.Mutex // guards file
}

type podLookup struct {
	ips []string
	err error
}

type podConn struct {
	conn net.Conn
	ip   string
	err  error
}

func (d *podDialer) dial(ctx context.Context, network, address string) (net.Conn, error) {
	host, port, err := net.SplitHostPort(address)
	if err != nil || host != podHost {
		return d.connect(ctx, network, address)
	}

	ctx, cancel := context.WithCancel(ctx)
	defer cancel()
	start := time.Now()

	lookup := make(chan podLookup, 1)
	go func() {
		ips, err := d.lookup(ctx, host)
		if err == nil && len(ips) == 0 {
			err = errors.New("no address")
		}
		lookup <- podLookup{ips, err}
	}()

	conns := make(chan podConn)
	tried := map[string]bool{}
	pending := 0
	try := func(ip string) {
		if ip == "" || tried[ip] {
			return
		}
		tried[ip] = true
		pending++
		go func() {
			c, err := d.connect(ctx, network, net.JoinHostPort(ip, port))
			select {
			case conns <- podConn{c, ip, err}:
			case <-ctx.Done():
				// another address was faster, or the caller gave up
				if err == nil {
					c.Close()
				}
			}
		}()
	}

	last := d.last()
	timer := time.NewTimer(d.wait)
	defer timer.Stop()
	waited := timer.C
	lookupState := "still waiting"
	var failed error

	for {
		select {
		case r := <-lookup:
			took := time.Since(start).Milliseconds()
			if r.err != nil {
				lookupState = fmt.Sprintf("failed after %d ms: %v", took, r.err)
				failed = r.err
				if last != "" && !tried[last] {
					log.Println("wire-pod lookup", lookupState, "- using the last address", last)
				}
				try(last)
			} else {
				lookupState = fmt.Sprintf("took %d ms", took)
				for _, ip := range r.ips {
					try(ip)
				}
			}
			lookup, waited = nil, nil

		case <-waited:
			waited = nil
			if last != "" {
				log.Println("wire-pod lookup is slow - using the last address", last)
			}
			try(last)

		case c := <-conns:
			pending--
			if c.err == nil {
				if took := time.Since(start); took > podSlow {
					log.Println("Connecting to wire-pod at", c.ip, "took", took.Milliseconds(), "ms, lookup", lookupState)
				}
				d.remember(c.ip, last)
				return c.conn, nil
			}
			failed = c.err
			if lookup == nil {
				// the address from the lookup didn't work
				try(last)
			}

		case <-ctx.Done():
			log.Println("No connection to wire-pod after", time.Since(start).Milliseconds(), "ms, lookup",
				lookupState+", addresses tried:", len(tried))
			return nil, ctx.Err()
		}

		if lookup == nil && pending == 0 {
			return nil, failed
		}
	}
}

func (d *podDialer) last() string {
	d.mu.Lock()
	defer d.mu.Unlock()
	data, err := os.ReadFile(d.file)
	if err != nil {
		return ""
	}
	ip := strings.TrimSpace(string(data))
	if !isHomeAddress(ip) {
		return ""
	}
	return ip
}

// remember writes only when the address changed.
func (d *podDialer) remember(ip, last string) {
	if ip == last || !isHomeAddress(ip) {
		return
	}
	d.mu.Lock()
	defer d.mu.Unlock()
	if err := WriteFileSync(d.file, []byte(ip+"\n"), 0644); err != nil {
		log.Println("Couldn't save wire-pod's address:", err)
	}
}

func isHomeAddress(s string) bool {
	ip := net.ParseIP(s)
	return ip != nil && ip.To4() != nil && ip.IsPrivate()
}
