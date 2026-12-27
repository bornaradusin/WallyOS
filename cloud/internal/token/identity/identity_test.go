package identity

import (
	"os"
	"path/filepath"
	"testing"

	jwt "github.com/dgrijalva/jwt-go"
)

func TestInit(t *testing.T) {
	tok, err := jwt.NewWithClaims(jwt.SigningMethodHS256, jwt.MapClaims{
		"token_id": "a", "token_type": "user+robot", "user_id": "u", "requestor_id": "vic:00000000",
		"iat": "2026-01-01T00:00:00Z", "expires": "2036-01-01T00:00:00Z",
	}).SignedString([]byte("k"))
	if err != nil {
		t.Fatal(err)
	}
	dir := t.TempDir()
	c := &fileProvider{jwtPath: dir}
	if _, err := c.ParseAndStoreToken(tok); err != nil {
		t.Fatal(err)
	}
	c = &fileProvider{jwtPath: dir}
	if err := c.init(); err != nil || c.GetToken() == nil || c.GetToken().UserID() != "u" {
		t.Fatalf("saved token not read back: %v", err)
	}
	// left empty by a restart in older versions: no token, not an error
	file := filepath.Join(dir, jwtFile)
	os.WriteFile(file, nil, 0777)
	c = &fileProvider{jwtPath: dir}
	if err := c.init(); err != nil || c.GetToken() != nil {
		t.Errorf("empty file: %v", err)
	}
	if _, err := os.Stat(file); err == nil {
		t.Error("empty file kept")
	}
	os.WriteFile(file, []byte("junk"), 0777)
	if err := c.init(); err == nil {
		t.Error("no error for a damaged token")
	}
}
