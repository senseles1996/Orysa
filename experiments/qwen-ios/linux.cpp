#include "Probe.hpp"
#include <sys/resource.h>
#include <cstdio>

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    try {
        const auto start = lw9::Clock::now();
        lw9::Runtime runtime;
        lw9::Probe model(argv[1]);
        std::printf("Linux CPU, llama.cpp b13895, load %.0f ms\n", lw9::ms(start));
        for (auto sample : lw9::cases) {
            const auto row = model.run(sample, [] {});
            rusage mem{};
            getrusage(RUSAGE_SELF, &mem);
            std::printf("\n%s\n%s\nTTFT %.0f ms, total %.0f ms, tokens %d/%d, complete %d, peak RSS %.1f MiB\n",
                        sample, row.text.c_str(), row.first, row.total, row.prompt,
                        row.generated, row.complete, mem.ru_maxrss / 1024.0);
            std::fflush(stdout);
        }
    } catch (const std::exception &e) {
        std::fprintf(stderr, "%s\n", e.what());
        return 1;
    }
}
