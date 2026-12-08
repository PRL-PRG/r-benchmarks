# Build or clean marker.c (perf record's phase clock) and counters.c (the
# harness's hardware counters: RBENCH_COUNTERS=perf/counters.so)
R ?= R

.PHONY: marker counters clean

marker: marker.so

counters: counters.so

marker.so: marker.c
	$(R) CMD SHLIB marker.c -o marker.so

# no R headers: one build serves every R version
counters.so: counters.c
	$(CC) -O2 -shared -fPIC -o counters.so counters.c

clean:
	rm -f marker.o marker.so counters.so
