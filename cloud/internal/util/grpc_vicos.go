// +build vicos

package util

import (
	"context"
	"net"

	"github.com/digital-dream-labs/vector-cloud/internal/robot"

	"google.golang.org/grpc"
)

func init() {
	platformOpts = append(platformOpts, grpc.WithContextDialer(func(ctx context.Context, address string) (net.Conn, error) {
		return DialWirePod(ctx, "tcp", address)
	}))
	if opt := robot.OSUserAgent(); opt != nil {
		platformOpts = append(platformOpts, opt)
	}
}
