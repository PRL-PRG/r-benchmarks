/* Instructions and cycles, for R's .C() (no R headers, so one build serves
 * every R version):
 *   .C("counters_open", ok = integer(1))     once
 *   .C("counters_read", v = double(2))       before and after each iteration
 *
 * Linux: the calling thread's, user space only (perf_event_open).
 * macOS: the process's, user and kernel together (proc_pid_rusage; counting
 * user space alone takes root there). R runs one thread.
 */
#include <stdint.h>
#include <unistd.h>

#ifdef __APPLE__

#include <libproc.h>
#include <sys/resource.h>

static int usage(struct rusage_info_v4 *ri) {
    return proc_pid_rusage(getpid(), RUSAGE_INFO_V4, (rusage_info_t *)ri) == 0;
}

void counters_open(int *ok) {
    struct rusage_info_v4 ri;
    *ok = usage(&ri);
}

void counters_read(double *v) {
    struct rusage_info_v4 ri;
    if (!usage(&ri)) {
        v[0] = v[1] = -1;
        return;
    }
    v[0] = (double)ri.ri_instructions;
    v[1] = (double)ri.ri_cycles;
}

#else

#include <linux/perf_event.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>

static int leader = -1;

static int open_counter(uint64_t config, int group) {
    struct perf_event_attr a;
    memset(&a, 0, sizeof a);
    a.size = sizeof a;
    a.type = PERF_TYPE_HARDWARE;
    a.config = config;
    a.exclude_kernel = 1;
    a.exclude_hv = 1;
    a.read_format = PERF_FORMAT_GROUP;
    a.disabled = group == -1;   /* the group starts when the leader is enabled */
    return (int)syscall(SYS_perf_event_open, &a, 0, -1, group, 0);
}

void counters_open(int *ok) {
    *ok = 0;
    leader = open_counter(PERF_COUNT_HW_INSTRUCTIONS, -1);
    if (leader < 0 || open_counter(PERF_COUNT_HW_CPU_CYCLES, leader) < 0) return;
    *ok = ioctl(leader, PERF_EVENT_IOC_ENABLE, PERF_IOC_FLAG_GROUP) == 0;
}

void counters_read(double *v) {
    uint64_t buf[3];   /* nr, instructions, cycles */
    if (leader < 0 || read(leader, buf, sizeof buf) != sizeof buf) {
        v[0] = v[1] = -1;
        return;
    }
    v[0] = (double)buf[1];
    v[1] = (double)buf[2];
}

#endif
