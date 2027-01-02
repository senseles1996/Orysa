#pragma once
#ifdef __APPLE__
#include <llama/llama.h>
#else
#include <llama.h>
#endif
#include <chrono>
#include <memory>
#include <stdexcept>
#include <string>

namespace lw9 {
using Clock = std::chrono::steady_clock;
inline double ms(Clock::time_point start) {
    return std::chrono::duration<double, std::milli>(Clock::now() - start).count();
}

// Synthetic conversations only. Never pass unsanitized chat text into this template.
inline constexpr const char *cases[] = {
    "Я сьогодні так замахався на роботі, ледве доповз додому.",
    "Може, в суботу махнемо до озера?\nТа я вже й плед знайшла!",
    "Та не хочу я сьогодні кави, краще чай із м'ятою.",
    "Дощ таки пішов, а парасолька як завжди вдома.",
    "Вгадай, хто нарешті склав іспит з водіння!",
    "Ти ще не спиш?\nАга, кіт зайняв мою подушку."
};

struct Result {
    std::string text;
    int prompt = 0, generated = 0;
    bool complete = false;
    double first = 0, total = 0;
};

struct Runtime {
    Runtime() {
#ifndef __APPLE__
        ggml_backend_load_all();
#endif
        llama_backend_init();
    }
    ~Runtime() { llama_backend_free(); }
    Runtime(const Runtime &) = delete;
};
struct Probe {
    std::unique_ptr<llama_model, decltype(&llama_model_free)> model{nullptr, llama_model_free};

    explicit Probe(const char *path) {
        auto params = llama_model_default_params();
#ifdef __APPLE__
        params.n_gpu_layers = -1; // Metal
#else
        params.n_gpu_layers = 0; // Linux reference, not a device estimate
#endif
        model.reset(llama_model_load_from_file(path, params));
        if (!model) throw std::runtime_error("GGUF load failed");
    }

    template<class Check>
    Result run(const char *sample, Check check) const {
        auto start = Clock::now();
        // Independent recurrent state per synthetic conversation.
        auto params = llama_context_default_params();
        params.n_ctx = 512;
        params.n_batch = 256;
        params.n_ubatch = 128;
        params.n_threads = params.n_threads_batch = 4;
        std::unique_ptr<llama_context, decltype(&llama_free)> ctx{
            llama_init_from_model(model.get(), params), llama_free};
        if (!ctx) throw std::runtime_error("Context allocation failed");
        std::unique_ptr<llama_batch_ext, decltype(&llama_batch_ext_free)> batch{
            llama_batch_ext_init(ctx.get()), llama_batch_ext_free};
        std::unique_ptr<llama_sampler, decltype(&llama_sampler_free)> sampler{
            llama_sampler_init_greedy(), llama_sampler_free};
        if (!sampler || !batch) throw std::runtime_error("Sampling resources unavailable");
        auto vocab = llama_model_get_vocab(model.get());
        std::string prompt =
            "<|im_start|>system\nТи пишеш діалог двох персонажів чату, Місо й Бруно. "
            "Вони реагують на ситуацію та відповідають одне одному, не від імені людей. "
            "Дай рівно два рядки українською, кожен до восьми слів. "
            "Перший почни з «Місо:», другий з «Бруно:». Без опису дій, порад і пояснень."
            "<|im_end|>\n<|im_start|>user\n";
        prompt += sample;
        // Qwen3.5 chat template with enable_thinking=false.
        prompt += "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n";
        llama_token tokens[256];
        Result out;
        out.prompt = llama_tokenize(vocab, prompt.data(), static_cast<int>(prompt.size()),
                                     tokens, 256, false, true);
        if (out.prompt <= 0) throw std::runtime_error("Prompt too long or empty");
        int pos = 0;
        auto decode = [&](const llama_token *input, int n) {
            check();
            if (ms(start) > 60000) throw std::runtime_error("Case timed out");
            llama_batch_ext_clear(batch.get());
            for (int i = 0; i < n; ++i) {
                int j = llama_batch_ext_add_token(batch.get(), 0, input[i]);
                if (j < 0 || !llama_batch_ext_set_pos(batch.get(), j, &pos) ||
                    !llama_batch_ext_set_output_logits(batch.get(), j, i == n - 1))
                    throw std::runtime_error("Invalid batch");
                ++pos;
            }
            if (llama_process(ctx.get(), LLAMA_PROCESS_TYPE_DECODE, batch.get()) != 0)
                throw std::runtime_error("Decode failed");
        };
        decode(tokens, out.prompt);
        while (out.generated < 72) {
            llama_token id = llama_sampler_sample(sampler.get(), ctx.get(), -1);
            if (llama_vocab_is_eog(vocab, id)) { out.complete = true; break; }
            if (id == LLAMA_TOKEN_NULL) throw std::runtime_error("No token");
            if (!out.generated) out.first = ms(start);
            char piece[1024];
            int size = llama_token_to_piece(vocab, id, piece, sizeof(piece), 0, false);
            if (size < 0) throw std::runtime_error("Invalid token");
            out.text.append(piece, size);
            ++out.generated;
            decode(&id, 1);
        }
        out.total = ms(start);
        check();
        return out;
    }
};
}
