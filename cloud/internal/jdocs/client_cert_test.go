package jdocs

import (
	"context"
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"
	"math/big"
	"net"
	"testing"
	"time"

	pb "github.com/digital-dream-labs/api/go/jdocspb"
	"github.com/digital-dream-labs/vector-cloud/internal/config"
	"github.com/digital-dream-labs/vector-cloud/internal/token/identity"

	ac "github.com/aws/aws-sdk-go/aws/credentials"
	"github.com/gwatts/rootcerts"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials"
	"google.golang.org/grpc/peer"
)

func testCert(t *testing.T, cn string, hosts ...string) (tls.Certificate, *x509.Certificate) {
	t.Helper()
	key, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		t.Fatal(err)
	}
	tmpl := &x509.Certificate{SerialNumber: big.NewInt(time.Now().UnixNano()), Subject: pkix.Name{CommonName: cn},
		NotBefore: time.Now().Add(-time.Hour), NotAfter: time.Now().Add(time.Hour), DNSNames: hosts,
		IsCA: true, BasicConstraintsValid: true,
		KeyUsage:    x509.KeyUsageDigitalSignature | x509.KeyUsageCertSign,
		ExtKeyUsage: []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth, x509.ExtKeyUsageClientAuth}}
	der, err := x509.CreateCertificate(rand.Reader, tmpl, tmpl, &key.PublicKey, key)
	if err != nil {
		t.Fatal(err)
	}
	parsed, _ := x509.ParseCertificate(der)
	return tls.Certificate{Certificate: [][]byte{der}, PrivateKey: key}, parsed
}

type fakeProvider struct{ creds credentials.TransportCredentials }

func (f fakeProvider) Init() error                                        { return nil }
func (f fakeProvider) ParseAndStoreToken(string) (identity.Token, error) { return nil, nil }
func (f fakeProvider) GetToken() identity.Token                           { return nil }
func (f fakeProvider) CertCommonName() string                             { return "vic:00e20145" }
func (f fakeProvider) TransportCredentials() credentials.TransportCredentials {
	return f.creds
}

type fakeTokener struct{ ip identity.Provider }

func (f fakeTokener) Credentials() (credentials.PerRPCCredentials, error) { return noCreds{}, nil }
func (f fakeTokener) GetStsCredentials() (*ac.Credentials, error)         { return nil, nil }
func (f fakeTokener) IdentityProvider() identity.Provider                 { return f.ip }
func (f fakeTokener) UserID() string                                      { return "" }

type noCreds struct{}

func (noCreds) GetRequestMetadata(context.Context, ...string) (map[string]string, error) {
	return map[string]string{}, nil
}
func (noCreds) RequireTransportSecurity() bool { return true }

type seenServer struct {
	pb.UnimplementedJdocsServer
	got chan *x509.Certificate
}

func (s *seenServer) ReadDocs(ctx context.Context, _ *pb.ReadDocsReq) (*pb.ReadDocsResp, error) {
	var c *x509.Certificate
	if p, ok := peer.FromContext(ctx); ok {
		if ti, ok := p.AuthInfo.(credentials.TLSInfo); ok && len(ti.State.PeerCertificates) > 0 {
			c = ti.State.PeerCertificates[0]
		}
	}
	s.got <- c
	return &pb.ReadDocsResp{}, nil
}

// Wally shows his factory certificate when he reads his settings, the one his key requests use.
func TestSettingsShowRobotCertificate(t *testing.T) {
	serverCert, serverX509 := testCert(t, "escapepod.local", "localhost")
	robotCert, robotX509 := testCert(t, "vic:00e20145")

	lis, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	srv := &seenServer{got: make(chan *x509.Certificate, 1)}
	gs := grpc.NewServer(grpc.Creds(credentials.NewTLS(&tls.Config{
		Certificates: []tls.Certificate{serverCert}, ClientAuth: tls.RequestClientCert})))
	pb.RegisterJdocsServer(gs, srv)
	go gs.Serve(lis)
	defer gs.Stop()

	// The robot trusts this test server either way, so the test only checks the certificate he shows.
	rootcerts.ServerCertPool().AddCert(serverX509)
	roots := x509.NewCertPool()
	roots.AddCert(serverX509)
	robotCreds := credentials.NewTLS(&tls.Config{Certificates: []tls.Certificate{robotCert}, RootCAs: roots})
	_, port, _ := net.SplitHostPort(lis.Addr().String())
	urls := *config.Env()
	urls.JDocs = "localhost:" + port
	config.Use(&urls)

	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	c, err := newConn(ctx, &options{tokener: fakeTokener{fakeProvider{robotCreds}}})
	if err != nil {
		t.Fatal(err)
	}
	defer c.close()
	if _, err := c.client.ReadDocs(ctx, &pb.ReadDocsReq{Thing: "vic:00e20145"}); err != nil {
		t.Fatal(err)
	}
	got := <-srv.got
	if got == nil {
		t.Fatal("the robot did not show a certificate when reading his settings")
	}
	if !got.Equal(robotX509) {
		t.Fatal("the robot showed a different certificate from his factory one")
	}
}
