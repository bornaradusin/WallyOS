package config

import (
	"encoding/json"
	"io/ioutil"
	"os"

	"github.com/digital-dream-labs/vector-cloud/internal/fsroot"
)

// URLs represents a set of URLs where Anki's cloud services can be reached
type URLs struct {
	JDocs          string  `json:"jdocs"`
	Token          string  `json:"tms"`
	Chipper        string  `json:"chipper"`
	Check          string  `json:"check"`
	AppKey         string  `json:"appkey"`
	OffboardVision *string `json:"offboard_vision,omitempty"`
}

// DefaultURLs provides a default, hard-coded configuration that can be used
// if an expected configuration is not found on disk. WallyOS: wire-pod's escape-pod
// defaults (what wire-pod writes into server_config.json in escape-pod mode).
var DefaultURLs = URLs{
	JDocs:   "escapepod.local:443",
	Token:   "escapepod.local:443",
	Chipper: "escapepod.local:443",
	Check:   "escapepod.local/ok",
	AppKey:  "",
}

// Env represents the URLs associated with the most recent successful call to
// SetGlobal. Before this, it has the same values as DefaultURLs.
var Env = DefaultURLs

// SetGlobal sets the public Env variable to the URLs in the given filename. If the given
// filename is blank, a known hardcoded location for server_config.json on the robot is used.
func SetGlobal(filename string) error {
	urls, err := LoadURLs(filename)
	if err != nil {
		return err
	}
	Env = *urls
	return nil
}

var defaultFilename = "/anki/data/assets/cozmo_resources/config/server_config.json"
var wirepodFilename = "/data/data/server_config.json"

// LoadURLs attempts to load a URL config from the given filename. If the given filename
// is blank, a known hardcoded location for server_config.json on the robot is used.
func LoadURLs(filename string) (*URLs, error) {
	if filename == "" {
		if _, err := os.Open(fsroot.RobotPath(wirepodFilename)); err != nil {
			filename = fsroot.RobotPath(defaultFilename)
		} else {
			filename = fsroot.RobotPath(wirepodFilename)
		}
	}
	buf, err := ioutil.ReadFile(filename)
	if err != nil {
		return nil, err
	}
	var urls URLs
	if err := json.Unmarshal(buf, &urls); err != nil {
		return nil, err
	}
	return &urls, nil
}
