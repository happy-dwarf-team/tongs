// The game's frames reach the dispatcher while Anvil keeps Tongs suspended (src/game_frame.cpp, #259): run against a
// stand-in AnvilHost that publishes as Anvil 1.29 does, to no subscription whose owner is suspended. No game is needed.
#include "dispatcher.hpp"
#include "frame_stats.hpp"
#include "game_frame.hpp"

#include <anvil/anvil.hpp>
#include <anvil/anvil_game.h>

#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <set>
#include <string>
#include <string_view>
#include <thread>
#include <vector>

namespace {

int g_failures = 0;
#define CHECK(condition)                                                         \
    do {                                                                         \
        if (!(condition)) {                                                      \
            ++g_failures;                                                        \
            std::printf("FAILED %s:%d: %s\n", __FILE__, __LINE__, #condition);   \
        }                                                                        \
    } while (0)

int g_plugin_tag = 0, g_reads_tag = 0;
AnvilPlugin* const kPlugin = reinterpret_cast<AnvilPlugin*>(&g_plugin_tag);
AnvilPlugin* const kReads = reinterpret_cast<AnvilPlugin*>(&g_reads_tag);

// The stand-in: one subscription list, the suspended owners, and what module() answers for "reads".
struct Subscription {
    AnvilPlugin* owner;
    std::string event;
    AnvilEventCallback callback;
    void* context;
};
std::vector<Subscription> g_subscriptions;
std::set<AnvilPlugin*> g_suspended;
AnvilResult g_module_result = ANVIL_OK;
AnvilGameService g_game{};

AnvilHost MakeHost() {
    AnvilHost h{};
    h.size = sizeof h;
    h.api_version = ANVIL_API_VERSION;
    h.anvil_version = "1.29.0";
    h.log = [](AnvilPlugin*, AnvilLogLevel, const char*) {};
    h.get_service = [](AnvilPlugin*, const char* name, std::uint32_t) -> const void* {
        return std::string_view(name) == ANVIL_GAME_SERVICE ? &g_game : nullptr;
    };
    h.subscribe = [](AnvilPlugin* self, const char* event, AnvilEventCallback callback, void* context) -> AnvilResult {
        g_subscriptions.push_back({self, event, callback, context});
        return ANVIL_OK;
    };
    h.module = [](AnvilPlugin* self, const char* module, AnvilPlugin** out) -> AnvilResult {
        *out = nullptr;
        if (self != kPlugin || std::string_view(module) != "reads") return ANVIL_ERROR_NOT_DECLARED;
        if (g_module_result == ANVIL_OK) *out = kReads;
        return g_module_result;
    };
    return h;
}

// One frame of the main loop, as anvil-game publishes it and Anvil 1.29 hands it out.
void PublishFrame(std::uint64_t number) {
    const AnvilGameFrame frame{sizeof(AnvilGameFrame), 0, number};
    for (const Subscription& s : g_subscriptions) {
        if (s.event == ANVIL_GAME_EVENT_FRAME && !g_suspended.contains(s.owner)) {
            s.callback(s.event.c_str(), &frame, s.context);
        }
    }
}

std::uint64_t NowMs() {
    return static_cast<std::uint64_t>(
        std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch())
            .count());
}

// A read on the main thread, as a pipe thread asks for it, while the game draws frames: was it answered?
bool ReadAnswered(tongs::Dispatcher& dispatcher, int timeout_ms) {
    tongs::Dispatcher::Outcome outcome;
    std::atomic<bool> done{false};
    std::thread pipe([&] {
        outcome = dispatcher.Run(tongs::Dispatcher::Kind::Read, [] { return std::string("read"); }, timeout_ms);
        done = true;
    });
    for (std::uint64_t frame = 1; !done; ++frame) {
        PublishFrame(frame);
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    pipe.join();
    return outcome.ran && outcome.answer == "read";
}

// Tongs as it loads: the frames subscribed through the handle FrameHostOf chooses.
struct Loaded {
    tongs::Dispatcher dispatcher{NowMs};
    tongs::FrameStats stats;
    tongs::FrameHost frames;

    explicit Loaded(AnvilResult module_result) {
        g_subscriptions.clear();
        g_suspended.clear();
        g_module_result = module_result;
        frames = tongs::FrameHostOf(anvil::Host{});
        CHECK(tongs::SubscribeOuterFrames(frames.host, &dispatcher, &stats).empty());
        CHECK(g_subscriptions.size() == 1);
    }
};

void TestReadsGoOnWhileSuspended() {
    Loaded t(ANVIL_OK);
    CHECK(t.frames.is_module && t.frames.host.self() == kReads);
    CHECK(g_subscriptions[0].owner == kReads);
    CHECK(ReadAnswered(t.dispatcher, 10'000));
    g_suspended = {kPlugin};  // ironman or multiplayer, not allowed: the plugin, and not its module
    CHECK(ReadAnswered(t.dispatcher, 10'000));
    g_suspended.clear();
    CHECK(ReadAnswered(t.dispatcher, 10'000));
}

// The player turned the module off, or Anvil refuses it: the plugin's own handle, as up to 0.39, whose
// reads end where Anvil suspends Tongs.
void TestWithoutTheModule(AnvilResult module_result) {
    Loaded t(module_result);
    CHECK(!t.frames.is_module && t.frames.host.self() == kPlugin);
    CHECK(g_subscriptions[0].owner == kPlugin);
    CHECK(ReadAnswered(t.dispatcher, 10'000));
    g_suspended = {kPlugin};
    CHECK(!ReadAnswered(t.dispatcher, 50));
}

}  // namespace

int main() {
    static const AnvilHost host = MakeHost();
    anvil::detail::g_host.store(&host);
    anvil::detail::g_self.store(kPlugin);
    TestReadsGoOnWhileSuspended();
    TestWithoutTheModule(ANVIL_ERROR_DISABLED);
    TestWithoutTheModule(ANVIL_ERROR_UNSUPPORTED);
    std::printf("%s\n", g_failures == 0 ? "ok" : "FAIL");
    return g_failures == 0 ? 0 : 1;
}
