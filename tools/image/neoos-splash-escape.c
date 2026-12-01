/* neoos-splash-escape — VolUp+VolDown ≥1s during Armada splash → verbose console.
 * Built aarch64-static and injected into the rebranded initrd.
 */
#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/input.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <time.h>
#include <unistd.h>

#define MAX_FDS 32
#define HOLD_MS 1000

static int vol_up;
static int vol_down;
static struct timespec both_since;
static int both_armed;

static int64_t ms_since(const struct timespec *t) {
  struct timespec n;
  clock_gettime(CLOCK_MONOTONIC, &n);
  return (int64_t)(n.tv_sec - t->tv_sec) * 1000 +
         (n.tv_nsec - t->tv_nsec) / 1000000;
}

static void kill_matching(void) {
  DIR *d = opendir("/proc");
  struct dirent *de;
  if (!d)
    return;
  while ((de = readdir(d)) != NULL) {
    char path[64], buf[256];
    int pfd, n;
    long pid;
    char *end;
    if (de->d_name[0] < '1' || de->d_name[0] > '9')
      continue;
    pid = strtol(de->d_name, &end, 10);
    if (*end != '\0' || pid <= 1)
      continue;
    snprintf(path, sizeof path, "/proc/%ld/comm", pid);
    pfd = open(path, O_RDONLY);
    if (pfd < 0)
      continue;
    n = (int)read(pfd, buf, sizeof buf - 1);
    close(pfd);
    if (n <= 0)
      continue;
    buf[n] = '\0';
    if (buf[n - 1] == '\n')
      buf[n - 1] = '\0';
    /* exec -a '@armada-splash' still leaves comm as armada-splash. */
    if (strstr(buf, "armada-splash") == NULL && strstr(buf, "neoos-splash") == NULL &&
        strcmp(buf, "plymouthd") != 0)
      continue;
    if ((pid_t)pid == getpid())
      continue;
    (void)kill((pid_t)pid, SIGKILL);
  }
  closedir(d);
}

static void trigger(void) {
  int fd;
  mkdir("/run/armada", 0755);
  fd = open("/run/armada/verbose", O_WRONLY | O_CREAT | O_TRUNC, 0644);
  if (fd >= 0) {
    (void)write(fd, "1\n", 2);
    close(fd);
  }
  fd = open("/proc/sys/kernel/printk", O_WRONLY);
  if (fd >= 0) {
    (void)write(fd, "7 4 1 7\n", 8);
    close(fd);
  }
  kill_matching();
  (void)system("pkill -9 -f armada-splash 2>/dev/null || true");
  (void)system("pkill -9 -x plymouthd 2>/dev/null || true");
  /* Rootfs: take the VT immediately (path unit may race). */
  if (access("/usr/libexec/neoos/neoos-verbose-console", X_OK) == 0)
    (void)system("/usr/libexec/neoos/neoos-verbose-console");
  _exit(0);
}

static void on_key(uint16_t code, int32_t value) {
  int pressed = value != 0;
  if (code == KEY_VOLUMEUP)
    vol_up = pressed;
  else if (code == KEY_VOLUMEDOWN)
    vol_down = pressed;
  else
    return;

  if (vol_up && vol_down) {
    if (!both_armed) {
      clock_gettime(CLOCK_MONOTONIC, &both_since);
      both_armed = 1;
    } else if (ms_since(&both_since) >= HOLD_MS) {
      trigger();
    }
  } else {
    both_armed = 0;
  }
}

int main(void) {
  struct pollfd pfds[MAX_FDS];
  int nfd = 0;
  DIR *d;
  struct dirent *de;

  d = opendir("/dev/input");
  if (!d)
    return 1;
  while ((de = readdir(d)) != NULL && nfd < MAX_FDS) {
    char path[256];
    int fd;
    if (strncmp(de->d_name, "event", 5) != 0)
      continue;
    snprintf(path, sizeof path, "/dev/input/%s", de->d_name);
    fd = open(path, O_RDONLY | O_NONBLOCK);
    if (fd < 0)
      continue;
    pfds[nfd].fd = fd;
    pfds[nfd].events = POLLIN;
    nfd++;
  }
  closedir(d);
  if (nfd == 0)
    return 1;

  for (;;) {
    int pr = poll(pfds, (nfds_t)nfd, 100);
    if (pr < 0) {
      if (errno == EINTR)
        continue;
      break;
    }
    if (vol_up && vol_down && both_armed && ms_since(&both_since) >= HOLD_MS)
      trigger();
    if (pr == 0)
      continue;
    for (int i = 0; i < nfd; i++) {
      struct input_event ev;
      if (!(pfds[i].revents & POLLIN))
        continue;
      for (;;) {
        ssize_t n = read(pfds[i].fd, &ev, sizeof ev);
        if (n != (ssize_t)sizeof ev)
          break;
        if (ev.type == EV_KEY)
          on_key(ev.code, ev.value);
      }
    }
  }
  return 1;
}
