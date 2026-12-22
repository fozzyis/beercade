// PID 1 for verify_16kb_qemu.py: proves the kernel really uses 16 KiB pages,
// runs every command in /tests.list, reports over the console, powers off.
#include <errno.h>
#include <fcntl.h>
#include <net/if.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <termios.h>
#include <unistd.h>

static int failures;

static void report(const char *name, int ok, const char *detail)
{
    printf("@@%s %s %s\n", ok ? "PASS" : "FAIL", name, detail);
    if (!ok)
        failures++;
}

static void setup(void)
{
    const char *dirs[] = {"/proc", "/sys", "/dev", "/tmp", "/run", "/data"};
    for (size_t i = 0; i < sizeof dirs / sizeof *dirs; i++)
        mkdir(dirs[i], 0755);
    mount("proc", "/proc", "proc", 0, "");
    mount("sysfs", "/sys", "sysfs", 0, "");
    mount("devtmpfs", "/dev", "devtmpfs", 0, "");
    mkdir("/dev/shm", 01777);
    mount("tmpfs", "/dev/shm", "tmpfs", 0, "");
    mount("tmpfs", "/tmp", "tmpfs", 0, "");
    mount("tmpfs", "/run", "tmpfs", 0, "");

    // Loopback, for tests that bind to 127.0.0.1.
    struct ifreq ifr = {0};
    int s = socket(AF_INET, SOCK_DGRAM, 0);
    strcpy(ifr.ifr_name, "lo");
    ifr.ifr_flags = IFF_UP | IFF_RUNNING;
    if (s < 0 || ioctl(s, SIOCSIFFLAGS, &ifr) < 0)
        perror("lo up");
    if (s >= 0)
        close(s);
}

static void check_pages(void)
{
    char detail[96];
    long page = sysconf(_SC_PAGESIZE);
    snprintf(detail, sizeof detail, "PAGE_SIZE=%ld", page);
    report("page-size", page == 16384, detail);

    // A 4 KiB-aligned address must be refused, a 16 KiB-aligned one accepted.
    char *p = mmap(NULL, 65536, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    int bad = mprotect(p + 4096, 4096, PROT_READ);
    int bad_errno = errno;
    int good = mprotect(p + 16384, 4096, PROT_READ | PROT_EXEC);
    snprintf(detail, sizeof detail, "4K offset: %s, 16K offset: %s",
             bad == 0 ? "accepted" : strerror(bad_errno), good == 0 ? "accepted" : strerror(errno));
    report("mprotect-granularity", bad == -1 && bad_errno == EINVAL && good == 0, detail);
}

static void run_test(char *line)
{
    char *argv[32], detail[64];
    int argc = 0, status = 0;
    for (char *tok = strtok(line, "\t"); tok && argc < 31; tok = strtok(NULL, "\t"))
        argv[argc++] = tok;
    argv[argc] = NULL;
    if (argc < 2)
        return;
    printf("@@RUN %s\n", argv[0]);
    pid_t pid = fork();
    if (pid == 0) {
        alarm(240);
        dup2(1, 2);
        if (chdir("/tmp") == 0)
            execv(argv[1], argv + 1);
        printf("exec %s: %s\n", argv[1], strerror(errno));
        _exit(127);
    }
    while (waitpid(pid, &status, 0) < 0 && errno == EINTR)
        ;
    if (WIFSIGNALED(status))
        snprintf(detail, sizeof detail, "signal %d (%s)", WTERMSIG(status), strsignal(WTERMSIG(status)));
    else
        snprintf(detail, sizeof detail, "exit %d", WEXITSTATUS(status));
    report(argv[0], WIFEXITED(status) && WEXITSTATUS(status) == 0, detail);
}

int main(void)
{
    setvbuf(stdout, NULL, _IOLBF, 0);
    setup();
    setenv("HOME", "/tmp", 1);
    setenv("PATH", "/bin", 1);
    setenv("RUST_BACKTRACE", "1", 1);
    check_pages();

    FILE *f = fopen("/tests.list", "r");
    char line[4096];
    while (f && fgets(line, sizeof line, f)) {
        line[strcspn(line, "\n")] = 0;
        run_test(line);
    }
    printf("@@DONE failures=%d\n", failures);
    fflush(stdout);
    tcdrain(1);
    sync();
    reboot(RB_POWER_OFF);
    return 0;
}
