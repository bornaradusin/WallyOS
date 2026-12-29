/**
 * File: wallyEvent.h
 *
 * Description: WallyOS. Tell wire-pod about something that happened on the robot (button press, asleep, a
 *              message shown...): runs /anki/bin/wally-event.sh in the background, which POSTs the "key=value"
 *              lines to wire-pod's /api-sdk/wally_event (only a wire-pod on the local network). Fire and forget;
 *              returns at once. Used by vic-engine and vic-anim. See docs/wirepod-interface.md.
 **/

#ifndef __Coretech_Common_Engine_Utils_WallyEvent_H__
#define __Coretech_Common_Engine_Utils_WallyEvent_H__

#include <fcntl.h>
#include <spawn.h>
#include <string>
#include <sys/wait.h>
#include <unistd.h>

extern char** environ;

namespace Anki {
namespace WallyEvent {

inline void Post(const std::string& lines)
{
  // sh starts the script in the background and exits at once (no zombie, nothing to wait for later);
  // the lines go in as an argument, never through the shell's parser
  const char* argv[] = { "/bin/sh", "-c", "/bin/sh \"$0\" \"$1\" </dev/null >/dev/null 2>&1 &",
                         "/anki/bin/wally-event.sh", lines.c_str(), nullptr };
  pid_t pid = 0;
  if( posix_spawn(&pid, "/bin/sh", nullptr, nullptr, const_cast<char* const*>(argv), environ) == 0 ) {
    int status = 0;
    waitpid(pid, &status, 0);
  }
}

// Ask wally-services.sh to send the settings report now instead of within 15 s (alarm, deep_sleep and mic changes).
// It waits on this pipe; without it nothing happens here and the change goes out with the next report.
inline void ReportNow()
{
  const int fd = open("/tmp/wally_report_now", O_WRONLY | O_NONBLOCK | O_CLOEXEC);
  if( fd >= 0 ) {
    const ssize_t n = write(fd, "\n", 1);
    (void)n;
    close(fd);
  }
}

} // namespace WallyEvent
} // namespace Anki

#endif
