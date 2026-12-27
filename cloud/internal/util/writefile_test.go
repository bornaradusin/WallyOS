package util

import (
	"os"
	"path/filepath"
	"testing"
)

func TestWriteFileSync(t *testing.T) {
	dir := t.TempDir()
	p := filepath.Join(dir, "token")
	for _, want := range []string{"first", "2"} {
		if err := WriteFileSync(p, []byte(want), 0660); err != nil {
			t.Fatal(err)
		}
		if got, _ := os.ReadFile(p); string(got) != want {
			t.Fatalf("got %q, want %q", got, want)
		}
	}
	if st, _ := os.Stat(p); st.Mode().Perm() != 0660 {
		t.Errorf("mode %v", st.Mode())
	}
	if files, _ := os.ReadDir(dir); len(files) != 1 {
		t.Errorf("%d files left, want 1", len(files))
	}
	if WriteFileSync(filepath.Join(dir, "missing", "x"), nil, 0660) == nil {
		t.Error("no error for a missing folder")
	}
}
