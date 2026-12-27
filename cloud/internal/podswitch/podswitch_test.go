package podswitch

import (
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"math/big"
	"net"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"github.com/digital-dream-labs/vector-cloud/internal/config"
)

func TestParseAddress(t *testing.T) {
	good := map[string]string{
		"192.168.1.5":          "192.168.1.5:443",
		"192.168.1.5:8443":     "192.168.1.5:8443",
		"10.0.0.7":             "10.0.0.7:443",
		"escapepod.local":      "escapepod.local:443",
		"escapepod.local:8084": "escapepod.local:8084",
	}
	for in, want := range good {
		h, p, err := parseAddress(in)
		if err != nil || h+":"+p != want {
			t.Errorf("%s: got %s:%s, %v", in, h, p, err)
		}
	}
	for _, in := range []string{"", "8.8.8.8", "127.0.0.1", "example.com", "192.168.1", "192.168.1.5:", "192.168.1.5:0",
		"192.168.1.5:70000", "192.168.1.5/x", "fe80::1", "a@192.168.1.5", `192.168.1.5","x":"`} {
		if _, _, err := parseAddress(in); err == nil {
			t.Errorf("%q was accepted", in)
		}
	}
}

// server runs a TLS server on 127.0.0.1 with a certificate made out to ip, like wire-pod's (signed by a CA nobody has).
func server(t *testing.T, ip string, notAfter time.Time) (port string) {
	key := func() *ecdsa.PrivateKey {
		k, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
		if err != nil {
			t.Fatal(err)
		}
		return k
	}
	caKey, leafKey := key(), key()
	ca := &x509.Certificate{SerialNumber: big.NewInt(1), NotBefore: time.Now().Add(-48 * time.Hour), NotAfter: time.Now().Add(time.Hour), IsCA: true, BasicConstraintsValid: true}
	leaf := &x509.Certificate{SerialNumber: big.NewInt(2), NotBefore: time.Now().Add(-48 * time.Hour), NotAfter: notAfter, IPAddresses: []net.IP{net.ParseIP(ip)}}
	der, err := x509.CreateCertificate(rand.Reader, leaf, ca, &leafKey.PublicKey, caKey)
	if err != nil {
		t.Fatal(err)
	}
	l, err := tls.Listen("tcp", "127.0.0.1:0", &tls.Config{Certificates: []tls.Certificate{{Certificate: [][]byte{der}, PrivateKey: leafKey}}})
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { l.Close() })
	go func() {
		for {
			c, err := l.Accept()
			if err != nil {
				return
			}
			go func() { c.(*tls.Conn).Handshake(); c.Close() }()
		}
	}()
	_, port, _ = net.SplitHostPort(l.Addr().String())
	return port
}

func TestFetchCert(t *testing.T) {
	port := server(t, "127.0.0.1", time.Now().Add(time.Hour))
	cert, err := fetchCert("127.0.0.1", port)
	if err != nil {
		t.Fatal(err)
	}
	// with it in the pool, a normal verified connection works
	pool := x509.NewCertPool()
	pool.AppendCertsFromPEM(cert)
	c, err := tls.Dial("tcp", "127.0.0.1:"+port, &tls.Config{RootCAs: pool})
	if err != nil {
		t.Fatal("verified connection:", err)
	}
	c.Close()

	if _, err := fetchCert("127.0.0.1", server(t, "192.168.1.9", time.Now().Add(time.Hour))); err == nil {
		t.Error("accepted a certificate made out to another address")
	}
	if _, err := fetchCert("127.0.0.1", server(t, "127.0.0.1", time.Now().Add(-time.Hour))); err == nil {
		t.Error("accepted an expired certificate")
	}
}

func TestSaveAndUndo(t *testing.T) {
	root := t.TempDir()
	t.Setenv("VIC_FS_ROOT", root)
	dir := filepath.Join(root, "data/data")
	os.MkdirAll(dir, 0755)
	old := config.Env()
	c := &Change{old: old, urls: &config.URLs{JDocs: "192.168.1.5:443", Token: "192.168.1.5:443", Chipper: "192.168.1.5:443", Check: "192.168.1.5/ok"}, cert: []byte("cert")}
	config.Use(c.urls)
	if err := c.Save(); err != nil {
		t.Fatal(err)
	}
	// what the shell scripts look for
	b, _ := os.ReadFile(filepath.Join(dir, "server_config.json"))
	if !strings.Contains(string(b), `"chipper":"192.168.1.5:443"`) {
		t.Error("server_config.json:", string(b))
	}
	if err := config.SetGlobal(""); err != nil || config.Env().Token != "192.168.1.5:443" {
		t.Error("loading it again:", config.Env(), err)
	}
	if files, _ := os.ReadDir(dir); len(files) != 2 {
		t.Error("leftover files:", files)
	}
	c.Undo()
	if config.Env() != old {
		t.Error("Undo kept the new address")
	}
}
