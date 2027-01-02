package util

import (
	"context"
	"errors"
	"net"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"
)

const podTarget = podHost + ":443"

var errTest = errors.New("test error")

type fakeNet struct {
	mu    sync.Mutex
	up    map[string]bool // these answer
	stuck map[string]bool // these never answer, the others refuse
	tried []string
}

func (f *fakeNet) connect(ctx context.Context, _, address string) (net.Conn, error) {
	f.mu.Lock()
	f.tried = append(f.tried, address)
	up, stuck := f.up[address], f.stuck[address]
	f.mu.Unlock()
	if stuck {
		<-ctx.Done()
		return nil, ctx.Err()
	}
	if !up {
		return nil, errTest
	}
	c, _ := net.Pipe()
	return c, nil
}

func found(ips ...string) func(context.Context, string) ([]string, error) {
	return func(context.Context, string) ([]string, error) { return ips, nil }
}

func notFound(context.Context, string) ([]string, error) { return nil, errTest }

func silent(ctx context.Context, _ string) ([]string, error) {
	<-ctx.Done()
	return nil, ctx.Err()
}

func TestDialWirePod(t *testing.T) {
	const a, b = "192.168.1.5", "192.168.1.6"
	set := func(ips ...string) map[string]bool {
		m := map[string]bool{}
		for _, ip := range ips {
			m[ip+":443"] = true
		}
		return m
	}
	for _, tc := range []struct {
		name      string
		lookup    func(context.Context, string) ([]string, error)
		saved     string
		up, stuck map[string]bool
		ok        bool
		wantSaved string
	}{
		{"first time", found(a), "", set(a), nil, true, a},
		{"lookup fails", notFound, a, set(a), nil, true, a},
		{"lookup never answers", silent, a, set(a), nil, true, a},
		{"lookup fails, nothing saved", notFound, "", set(a), nil, false, ""},
		{"lookup never answers, nothing saved", silent, "", set(a), nil, false, ""},
		{"wire-pod moved", found(b), a, set(b), nil, true, b},
		{"wire-pod moved, old address stuck", found(b), a, set(b), set(a), true, b},
		{"lookup gives a dead address", found(b), a, set(a), nil, true, a},
		{"two addresses, first stuck", found(b, a), "", set(a), set(b), true, a},
		{"saved address is dead", notFound, a, nil, nil, false, a},
		{"connection stuck", found(a), a, nil, set(a), false, a},
		{"saved file is broken", notFound, "nonsense", set("nonsense"), nil, false, "nonsense"},
		{"public address isn't saved", found("8.8.8.8"), "", set("8.8.8.8"), nil, true, ""},
	} {
		t.Run(tc.name, func(t *testing.T) {
			file := filepath.Join(t.TempDir(), "ip")
			if tc.saved != "" {
				if err := os.WriteFile(file, []byte(tc.saved+"\n"), 0644); err != nil {
					t.Fatal(err)
				}
			}
			n := &fakeNet{up: tc.up, stuck: tc.stuck}
			d := &podDialer{lookup: tc.lookup, connect: n.connect, file: file, wait: 20 * time.Millisecond}
			ctx, cancel := context.WithTimeout(context.Background(), 300*time.Millisecond)
			defer cancel()
			c, err := d.dial(ctx, "tcp", podTarget)
			if (err == nil) != tc.ok {
				t.Fatalf("err = %v, want ok = %v", err, tc.ok)
			}
			if c != nil {
				c.Close()
			}
			got, _ := os.ReadFile(file)
			if s := strings.TrimSpace(string(got)); s != tc.wantSaved {
				t.Errorf("saved %q, want %q", s, tc.wantSaved)
			}
		})
	}
}

// A slow lookup that gives the new address still wins when the saved one is stuck.
func TestDialWirePodLateLookup(t *testing.T) {
	file := filepath.Join(t.TempDir(), "ip")
	os.WriteFile(file, []byte("192.168.1.5\n"), 0644)
	n := &fakeNet{up: map[string]bool{"192.168.1.6:443": true}, stuck: map[string]bool{"192.168.1.5:443": true}}
	d := &podDialer{connect: n.connect, file: file, wait: 10 * time.Millisecond,
		lookup: func(context.Context, string) ([]string, error) {
			time.Sleep(50 * time.Millisecond)
			return []string{"192.168.1.6"}, nil
		}}
	c, err := d.dial(context.Background(), "tcp", podTarget)
	if err != nil {
		t.Fatal(err)
	}
	c.Close()
}

func TestDialWirePodOtherHosts(t *testing.T) {
	n := &fakeNet{up: map[string]bool{"192.168.1.9:443": true, "example.com:443": true}}
	d := &podDialer{connect: n.connect, file: filepath.Join(t.TempDir(), "ip"),
		lookup: func(context.Context, string) ([]string, error) {
			t.Error("looked up another host")
			return nil, errTest
		}}
	for address := range n.up {
		c, err := d.dial(context.Background(), "tcp", address)
		if err != nil {
			t.Fatal(err)
		}
		c.Close()
	}
	if _, err := os.Stat(d.file); err == nil {
		t.Error("saved the address of another host")
	}
}
