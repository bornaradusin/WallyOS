package robot

import (
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/x509"
	"crypto/x509/pkix"
	"encoding/pem"
	"io/ioutil"
	"math/big"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestCheckFactoryCloudFiles(t *testing.T) {
	const esn = "00e00012"
	key, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		t.Fatal(err)
	}
	keyDER, err := x509.MarshalPKCS8PrivateKey(key)
	if err != nil {
		t.Fatal(err)
	}
	for _, c := range []struct {
		name, cn string
		orgs     []string
		year     int
		wantErr  string
	}{
		{"Anki Inc.", "vic:" + esn, []string{"Anki Inc."}, 2118, ""},
		{"Anki LLC", "vic:" + esn, []string{"Anki LLC"}, 2118, ""},
		{"other company", "vic:" + esn, []string{"Someone"}, 2118, "Organization mismatch"},
		{"no company", "vic:" + esn, nil, 2118, "Wrong number of Organizations"},
		{"other robot", "vic:00e00013", []string{"Anki LLC"}, 2118, "CommonName mismatch"},
		{"ends too soon", "vic:" + esn, []string{"Anki LLC"}, 2050, "NotAfter"},
	} {
		t.Run(c.name, func(t *testing.T) {
			dir, err := ioutil.TempDir("", "cert")
			if err != nil {
				t.Fatal(err)
			}
			defer os.RemoveAll(dir)
			tmpl := &x509.Certificate{
				SerialNumber: big.NewInt(1),
				Subject:      pkix.Name{CommonName: c.cn, Organization: c.orgs},
				NotBefore:    time.Date(2018, 1, 1, 0, 0, 0, 0, time.UTC),
				NotAfter:     time.Date(c.year, 1, 1, 0, 0, 0, 0, time.UTC),
			}
			der, err := x509.CreateCertificate(rand.Reader, tmpl, tmpl, &key.PublicKey, key)
			if err != nil {
				t.Fatal(err)
			}
			for name, data := range map[string][]byte{
				"Info" + esn + ".json": []byte(`{"CommonName":"vic:` + esn + `"}`),
				KeysFilename:           pem.EncodeToMemory(&pem.Block{Type: "PRIVATE KEY", Bytes: keyDER}),
				CertFilename:           pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: der}),
			} {
				if err := ioutil.WriteFile(filepath.Join(dir, name), data, 0600); err != nil {
					t.Fatal(err)
				}
			}
			err = CheckFactoryCloudFiles(dir, esn)
			if c.wantErr == "" && err != nil {
				t.Fatalf("refused: %v", err)
			}
			if c.wantErr != "" && (err == nil || !strings.Contains(err.Error(), c.wantErr)) {
				t.Fatalf("got %v, want %q", err, c.wantErr)
			}
		})
	}
}
