/*
 * Lab 3: standard vs cache-aware MergeSort in C, with an optional cache simulator.
 *
 * One source file, two builds:
 *   sortsim_fast   gcc -O2             real wall-clock timing, no simulation
 *   sortsim_sim    gcc -O2 -DSIM=1     counts L1/L2/L3 hits and misses
 *
 * Why simulate? Python lists hold pointers to separately allocated objects, and
 * the interpreter's own memory traffic swamps the array's, so profiling the
 * Python version with cachegrind mostly measures the interpreter. This C port
 * sorts a flat int32 array, so cache behaviour is that of the algorithm itself.
 *
 * Every read/write of the data arrays goes through read_item()/write_item().
 * In the SIM build each one is fed to a trace-driven model of this machine's
 * caches (LRU, 64-byte lines): L1d 32K 8-way, L2 256K 4-way, L3 8M 16-way. A
 * miss at one level becomes an access at the next. It is a model, not hardware
 * counters.
 *
 * Ranges are half-open: `start` is included, `end` is one past the last item.
 *
 * Usage:
 *   sortsim_* <standard|cache_aware> <item_count> <block_size> [seed]
 *   sortsim_sim scan <bytes> <passes>        (simulator self-check)
 * Output: one line of JSON.
 */
#define _POSIX_C_SOURCE 200809L /* clock_gettime under -std=c11 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#ifndef SIM
#define SIM 0
#endif

#define CACHE_LINE_BITS 6 /* 64-byte cache lines */
#define CACHE_LEVEL_COUNT 3
#define EMPTY_WAY UINT64_MAX

#if SIM
typedef struct {
    uint64_t set_count;
    uint64_t ways_per_set;
    uint64_t *line_in_way;      /* set_count * ways_per_set entries; EMPTY_WAY = nothing stored */
    uint64_t *last_used_in_way; /* time stamp of the last access, used to find the LRU way */
    uint64_t hits;
    uint64_t misses;
} Cache;

static Cache cache_levels[CACHE_LEVEL_COUNT]; /* index 0 = L1, 1 = L2, 2 = L3 */
static const struct {
    uint64_t size_bytes;
    uint64_t ways_per_set;
} CACHE_GEOMETRY[CACHE_LEVEL_COUNT] = {
    {32u * 1024, 8}, {256u * 1024, 4}, {8u * 1024 * 1024, 16}};
static uint64_t access_counter; /* increases on every lookup; serves as the LRU time stamp */

static void cache_init(void) {
    for (int level = 0; level < CACHE_LEVEL_COUNT; level++) {
        Cache *cache = &cache_levels[level];
        cache->ways_per_set = CACHE_GEOMETRY[level].ways_per_set;
        cache->set_count = CACHE_GEOMETRY[level].size_bytes /
                           ((1u << CACHE_LINE_BITS) * cache->ways_per_set);
        uint64_t way_count = cache->set_count * cache->ways_per_set;
        cache->line_in_way = malloc(way_count * sizeof *cache->line_in_way);
        cache->last_used_in_way = calloc(way_count, sizeof *cache->last_used_in_way);
        if (!cache->line_in_way || !cache->last_used_in_way) {
            fprintf(stderr, "out of memory\n");
            exit(1);
        }
        memset(cache->line_in_way, 0xff, way_count * sizeof *cache->line_in_way);
    }
}

/* Returns 1 on a hit. On a miss the least-recently-used way of the set is replaced. */
static int cache_lookup(Cache *cache, uint64_t cache_line) {
    uint64_t first_way = (cache_line % cache->set_count) * cache->ways_per_set;
    uint64_t victim_way = first_way;
    access_counter++;
    for (uint64_t way = first_way; way < first_way + cache->ways_per_set; way++) {
        if (cache->line_in_way[way] == cache_line) {
            cache->last_used_in_way[way] = access_counter;
            cache->hits++;
            return 1;
        }
        if (cache->line_in_way[way] == EMPTY_WAY) {
            victim_way = way; /* prefer an empty way */
        } else if (cache->line_in_way[victim_way] != EMPTY_WAY &&
                   cache->last_used_in_way[way] < cache->last_used_in_way[victim_way]) {
            victim_way = way;
        }
    }
    cache->line_in_way[victim_way] = cache_line;
    cache->last_used_in_way[victim_way] = access_counter;
    cache->misses++;
    return 0;
}

/* Feed one memory access to L1, then L2 if L1 missed, then L3 if L2 missed. */
static inline void record_access(const void *address) {
    uint64_t cache_line = (uint64_t)(uintptr_t)address >> CACHE_LINE_BITS;
    if (cache_lookup(&cache_levels[0], cache_line)) return;
    if (cache_lookup(&cache_levels[1], cache_line)) return;
    cache_lookup(&cache_levels[2], cache_line);
}
#define RECORD_ACCESS(address) record_access(address)
#else
#define RECORD_ACCESS(address) ((void)0)
#endif

static inline int32_t read_item(const int32_t *address) {
    RECORD_ACCESS(address);
    return *address;
}

static inline void write_item(int32_t *address, int32_t value) {
    RECORD_ACCESS(address);
    *address = value;
}

/* Merge sorted values[start,middle) and values[middle,end) via scratch, then copy back.
 * Needs start < middle < end. */
static void merge_ranges(int32_t *values, int32_t *scratch, size_t start, size_t middle,
                         size_t end) {
    size_t left_index = start;
    size_t right_index = middle;
    size_t output_index = start;
    int32_t left_value = read_item(values + left_index);
    int32_t right_value = read_item(values + right_index);
    for (;;) {
        if (left_value <= right_value) {
            write_item(scratch + output_index++, left_value);
            if (++left_index == middle) break;
            left_value = read_item(values + left_index);
        } else {
            write_item(scratch + output_index++, right_value);
            if (++right_index == end) break;
            right_value = read_item(values + right_index);
        }
    }
    while (left_index < middle) write_item(scratch + output_index++, read_item(values + left_index++));
    while (right_index < end) write_item(scratch + output_index++, read_item(values + right_index++));
    for (output_index = start; output_index < end; output_index++)
        write_item(values + output_index, read_item(scratch + output_index));
}

/* --- standard: top-down recursive ------------------------------------------------ */
static void sort_recursive(int32_t *values, int32_t *scratch, size_t start, size_t end) {
    if (end - start < 2) return;
    size_t middle = start + (end - start) / 2;
    sort_recursive(values, scratch, start, middle);
    sort_recursive(values, scratch, middle, end);
    merge_ranges(values, scratch, start, middle, end);
}

/* --- cache-aware: finish each block, then merge blocks bottom-up ----------------- */
static void merge_runs(int32_t *values, int32_t *scratch, size_t start, size_t end,
                       size_t run_length) {
    for (; run_length < end - start; run_length *= 2)
        for (size_t run_start = start; run_start < end; run_start += 2 * run_length) {
            size_t run_middle = run_start + run_length < end ? run_start + run_length : end;
            size_t run_end = run_start + 2 * run_length < end ? run_start + 2 * run_length : end;
            if (run_middle < run_end) merge_ranges(values, scratch, run_start, run_middle, run_end);
        }
}

static void sort_cache_aware(int32_t *values, int32_t *scratch, size_t item_count,
                             size_t block_size) {
    for (size_t block_start = 0; block_start < item_count; block_start += block_size)
        merge_runs(values, scratch, block_start,
                   block_start + block_size < item_count ? block_start + block_size : item_count, 1);
    merge_runs(values, scratch, 0, item_count, block_size);
}

/* --- harness --------------------------------------------------------------------- */
static void *alloc_cache_aligned(size_t byte_count) {
    size_t rounded_bytes = (byte_count + 63) / 64 * 64;
    /* 64-byte alignment makes the simulated cache lines deterministic. */
    void *memory = aligned_alloc(64, rounded_bytes ? rounded_bytes : 64);
    if (!memory) {
        fprintf(stderr, "out of memory\n");
        exit(1);
    }
    return memory;
}

static double seconds_now(void) {
    struct timespec time_now;
    clock_gettime(CLOCK_MONOTONIC, &time_now);
    return (double)time_now.tv_sec + (double)time_now.tv_nsec * 1e-9;
}

#if SIM
static void print_cache_levels(void) {
    static const char *level_names[CACHE_LEVEL_COUNT] = {"L1", "L2", "L3"};
    for (int level = 0; level < CACHE_LEVEL_COUNT; level++)
        printf(",\"%s\":{\"accesses\":%llu,\"hits\":%llu,\"misses\":%llu}", level_names[level],
               (unsigned long long)(cache_levels[level].hits + cache_levels[level].misses),
               (unsigned long long)cache_levels[level].hits,
               (unsigned long long)cache_levels[level].misses);
}

/* Read an array of `byte_count` bytes front to back, `pass_count` times. */
static int run_scan(size_t byte_count, unsigned long pass_count) {
    int32_t *array = alloc_cache_aligned(byte_count);
    size_t item_count = byte_count / sizeof *array;
    memset(array, 0, byte_count);
    volatile int32_t sink = 0;
    for (unsigned long pass = 0; pass < pass_count; pass++)
        for (size_t item_index = 0; item_index < item_count; item_index++)
            sink += read_item(array + item_index);
    (void)sink;
    printf("{\"mode\":\"scan\",\"bytes\":%zu,\"passes\":%lu", byte_count, pass_count);
    print_cache_levels();
    printf("}\n");
    return 0;
}
#endif

static uint64_t random_state;
static uint64_t next_random(void) { /* xorshift64 */
    random_state ^= random_state << 13;
    random_state ^= random_state >> 7;
    random_state ^= random_state << 17;
    return random_state;
}

int main(int argc, char **argv) {
#if SIM
    cache_init();
    if (argc == 4 && strcmp(argv[1], "scan") == 0)
        return run_scan(strtoull(argv[2], 0, 10), strtoul(argv[3], 0, 10));
#endif
    if (argc < 4) {
        fprintf(stderr, "usage: %s <standard|cache_aware> <item_count> <block_size> [seed]\n",
                argv[0]);
        return 2;
    }
    const char *variant = argv[1];
    int is_standard = strcmp(variant, "standard") == 0;
    if (!is_standard && strcmp(variant, "cache_aware") != 0) {
        fprintf(stderr, "unknown variant '%s'\n", variant);
        return 2;
    }
    size_t item_count = strtoull(argv[2], 0, 10);
    size_t block_size = strtoull(argv[3], 0, 10);
    unsigned long long seed = argc > 4 ? strtoull(argv[4], 0, 10) : 1;
    if (!is_standard && block_size < 1) {
        fprintf(stderr, "block size must be >= 1\n");
        return 2;
    }

    int32_t *values = alloc_cache_aligned(item_count * sizeof *values);
    int32_t *scratch = alloc_cache_aligned(item_count * sizeof *scratch);
    random_state = seed * 0x9E3779B97F4A7C15ull + 0x1234567ull;
    for (size_t item_index = 0; item_index < item_count; item_index++)
        values[item_index] = (int32_t)(next_random() >> 33); /* not traced */
    /* Remember a checksum so we can verify nothing was lost, not just the ordering. */
    uint64_t sum_before = 0;
    for (size_t item_index = 0; item_index < item_count; item_index++)
        sum_before += (uint64_t)values[item_index];

    double start_seconds = seconds_now();
    if (is_standard) sort_recursive(values, scratch, 0, item_count);
    else sort_cache_aware(values, scratch, item_count, block_size);
    double elapsed_seconds = seconds_now() - start_seconds;

    int sorted_correctly = 1;
    uint64_t sum_after = 0;
    for (size_t item_index = 0; item_index < item_count; item_index++) {
        sum_after += (uint64_t)values[item_index];
        if (item_index && values[item_index - 1] > values[item_index]) sorted_correctly = 0;
    }
    if (sum_after != sum_before) sorted_correctly = 0;

    printf("{\"variant\":\"%s\",\"n\":%zu,\"block\":%zu,\"seed\":%llu,\"sorted\":%s,\"seconds\":%.9f",
           variant, item_count, is_standard ? 0 : block_size, seed,
           sorted_correctly ? "true" : "false", elapsed_seconds);
#if SIM
    print_cache_levels();
#endif
    printf("}\n");
    free(values);
    free(scratch);
    return sorted_correctly ? 0 : 1;
}
