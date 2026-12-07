#include <memory>
#include <cstdint>
#include <print>
#include <optional>
#include <algorithm>
#include <chrono>
#include <SDL3/SDL.h>
#include "common.hpp"
#include "Vrenderer_with_memory.h"

constexpr std::uint32_t WIDTH { 320u };
constexpr std::uint32_t HEIGHT { 240u };
constexpr std::int32_t PIXEL_FORMAT { SDL_PIXELFORMAT_RGB24 };
constexpr std::size_t BYTES_PER_PIXEL { SDL_BYTESPERPIXEL(PIXEL_FORMAT) };

struct Window {
public:
    SDL_Window* window { nullptr };
    SDL_Renderer* renderer { nullptr };
    SDL_Texture* texture { nullptr };

    Window() {}

    Window(Window&& other) {
        texture = other.texture;
        renderer = other.renderer;
        window = other.window;
        other.texture = nullptr;
        other.renderer = nullptr;
        other.window = nullptr;
    }

    ~Window() noexcept {
        if (texture != nullptr) {
            SDL_DestroyTexture(texture);
        }
        if (renderer != nullptr) {
            SDL_DestroyRenderer(renderer);
        }
        if (window != nullptr) {
            SDL_DestroyWindow(window);
        }
    }

    Window& operator=(Window&& other) noexcept {
        if (texture != nullptr) {
            SDL_DestroyTexture(texture);
        }
        texture = other.texture;
        other.texture = nullptr;

        if (renderer != nullptr) {
            SDL_DestroyRenderer(renderer);
        }
        renderer = other.renderer;
        other.renderer = nullptr;

        if (window != nullptr) {
            SDL_DestroyWindow(window);
        }
        window = other.window;
        other.window = nullptr;

        return *this;
    }
};

static std::optional<struct Window> init_window() {
    SDL_SetAppMetadata("FPGAGameConsoleIR", "0.1", nullptr);

    if (!SDL_Init(SDL_INIT_VIDEO)) {
        std::println("Failed to initialize SDL: {}", SDL_GetError());
        return std::nullopt;
    }

    struct Window ret;

    if (!SDL_CreateWindowAndRenderer(
        "Framebuffer memory view", WIDTH, HEIGHT, SDL_WINDOW_RESIZABLE, &ret.window, &ret.renderer
    )) {
        std::println("Failed to create SDL window/renderer: {}", SDL_GetError());
        return std::nullopt;
    }

    if (!SDL_SetRenderLogicalPresentation(
        ret.renderer, WIDTH, HEIGHT, SDL_LOGICAL_PRESENTATION_LETTERBOX
    )) {
        std::println("Failed to set SDL logical presentation: {}", SDL_GetError());
        return std::nullopt;
    }

    ret.texture = SDL_CreateTexture(
        ret.renderer, SDL_PIXELFORMAT_RGB24, SDL_TEXTUREACCESS_STREAMING, WIDTH, HEIGHT
    );
    if (ret.texture == nullptr) {
        std::println("Failed to create an SDL texture: {}", SDL_GetError());
        return std::nullopt;
    }
    if (!SDL_SetTextureScaleMode(ret.texture, SDL_SCALEMODE_NEAREST)) {
        std::println("Failed to set the SDL texture scale mode: {}", SDL_GetError());
        return std::nullopt;
    }

    return ret;
}

static bool render_fb(Window& window, uint8_t* fb) {
    if (!SDL_UpdateTexture(window.texture, NULL, fb, WIDTH * BYTES_PER_PIXEL)) {
        std::println("Failed to update the SDL texture: {}", SDL_GetError());
        return false;
    }

    if (!SDL_RenderClear(window.renderer)) {
        std::println("SDL_RenderClear failed: {}", SDL_GetError());
        return false;
    }

    if (!SDL_RenderTexture(window.renderer, window.texture, NULL, NULL)) {
        std::println("Failed to render the SDL texture: {}", SDL_GetError());
        return false;
    }

    if (!SDL_RenderPresent(window.renderer)) {
        std::println("SDL_RenderPresent failed: {}", SDL_GetError());
        return false;
    }

    return true;
}

static void scan_memory(Vrenderer_with_memory& rend, std::uint8_t* fb) {
    for (std::size_t i { 0 }; i < WIDTH * HEIGHT; ++i) {
        rend.fb_rd_addr = i;
        rend.fb_rd_en = true;
        tick(rend);

        std::copy(
            reinterpret_cast<uint8_t*>(&rend.fb_rd_data),
            reinterpret_cast<uint8_t*>(&rend.fb_rd_data) + BYTES_PER_PIXEL,
            &fb[i * BYTES_PER_PIXEL]
        );
    }
}

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    auto rend = std::make_unique<Vrenderer_with_memory>();

    std::println("TESTING renderer_with_memory.");

    rend->clk = 0;
    rend->rst = 0;
    rend->fb_rd_addr = 0;
    rend->fb_rd_en = false;
    rend->eval();
    reset(*rend);

    for (std::size_t i { 0 }; i < 320 * 240; ++i) {
        tick(*rend);
    }

    auto window_opt { init_window() };
    if (!window_opt.has_value()) {
        std::println("Failed to initialize the SDL window.");
        return 1;
    }
    auto window { std::move(*window_opt) };

    auto fb { std::make_unique<uint8_t[]>(WIDTH * HEIGHT * BYTES_PER_PIXEL) };

    auto fps_last_printed { std::chrono::steady_clock::now() };
    std::uint32_t frames_cnt { 0u };
    bool running { true };
    while (running) {
        SDL_Event event;
        while (SDL_PollEvent(&event)) {
            if (event.type == SDL_EVENT_QUIT) {
                running = false;
            }
        }

        scan_memory(*rend, fb.get());
        render_fb(window, fb.get());

        ++frames_cnt;
        const auto now { std::chrono::steady_clock::now() };
        const std::chrono::duration<double> dur { now - fps_last_printed };
        if (dur >= std::chrono::seconds(1u)) {
            std::println("{:.1f} FPS", frames_cnt / dur.count());
            fps_last_printed = now;
            frames_cnt = 0u;
        }
    }

    return 0;
}
