// Package podswitch moves the robot to another wire-pod while he is running. The setup page sends
// the address over Bluetooth; the wire-pod's certificate comes from the wire-pod itself.
package podswitch

import (
	"crypto/tls"
	"crypto/x509"
	"encoding/json"
	"encoding/pem"
	"fmt"
	"net"
	"strconv"
	"time"

	"github.com/digital-dream-labs/vector-cloud/internal/config"
	"github.com/digital-dream-labs/vector-cloud/internal/fsroot"
	"github.com/digital-dream-labs/vector-cloud/internal/log"
	"github.com/digital-dream-labs/vector-cloud/internal/util"

	"github.com/gwatts/rootcerts"
)

const (
	epHost      = "escapepod.local"
	defaultPort = "443"
	dialTimeout = 8 * time.Second

	// the same files wire-pod's own SSH setup writes
	configFile = "/data/data/server_config.json"
	certFile   = "/data/data/wirepod-cert.crt"
)

// Change is a switch to another wire-pod that isn't saved yet.
type Change struct {
	old  *config.URLs
	urls *config.URLs
	cert []byte
}

// parseAddress accepts a private IPv4 address or escapepod.local, with or without a port.
func parseAddress(address string) (host, port string, err error) {
	host, port = address, defaultPort
	if h, p, e := net.SplitHostPort(address); e == nil {
		host, port = h, p
	}
	if n, e := strconv.Atoi(port); e != nil || n < 1 || n > 65535 {
		return "", "", fmt.Errorf("invalid wire-pod port %q", port)
	}
	if host == epHost {
		return host, port, nil
	}
	ip := net.ParseIP(host)
	if ip == nil || ip.To4() == nil || !ip.IsPrivate() {
		return "", "", fmt.Errorf("invalid wire-pod address %q", host)
	}
	return ip.String(), port, nil
}

// fetchCert gets the certificate the wire-pod at this address uses, which has to be made out to that address.
func fetchCert(host, port string) ([]byte, error) {
	// not verified against known roots: wire-pod signs its own, and this is how the robot gets to know it
	conn, err := tls.DialWithDialer(&net.Dialer{Timeout: dialTimeout}, "tcp", net.JoinHostPort(host, port),
		&tls.Config{InsecureSkipVerify: true, ServerName: host})
	if err != nil {
		return nil, err
	}
	defer conn.Close()
	leaf := conn.ConnectionState().PeerCertificates[0]
	if err := leaf.VerifyHostname(host); err != nil {
		return nil, err
	}
	if now := time.Now(); now.After(leaf.NotAfter) {
		return nil, x509.CertificateInvalidError{Cert: leaf, Reason: x509.Expired}
	}
	return pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: leaf.Raw}), nil
}

// Begin makes the wire-pod at address the one in use. Follow with Save or Undo.
func Begin(address string) (*Change, error) {
	host, port, err := parseAddress(address)
	if err != nil {
		return nil, err
	}
	cert, err := fetchCert(host, port)
	if err != nil {
		return nil, err
	}
	if !rootcerts.ServerCertPool().AppendCertsFromPEM(cert) {
		return nil, fmt.Errorf("the certificate of the wire-pod at %s can't be used", host)
	}
	server := net.JoinHostPort(host, port)
	c := &Change{
		old: config.Env(),
		urls: &config.URLs{
			JDocs:   server,
			Token:   server,
			Chipper: server,
			Check:   host + "/ok",
			AppKey:  config.Env().AppKey,
		},
		cert: cert,
	}
	config.Use(c.urls)
	log.Println("Trying the wire-pod at", server)
	return c, nil
}

// Undo goes back to the wire-pod that was in use before.
func (c *Change) Undo() {
	config.Use(c.old)
	log.Println("Back to the wire-pod at", c.old.Token)
}

// Save keeps the new wire-pod for the next start.
func (c *Change) Save() error {
	urls, err := json.Marshal(c.urls)
	if err != nil {
		return err
	}
	// the certificate first, so a saved address always has its certificate
	if err := util.WriteFileSync(fsroot.RobotPath(certFile), c.cert, 0644); err != nil {
		return err
	}
	if err := util.WriteFileSync(fsroot.RobotPath(configFile), urls, 0644); err != nil {
		return err
	}
	log.Println("Saved the wire-pod at", c.urls.Token)
	return nil
}
