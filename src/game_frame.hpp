#pragma once

#include "dispatcher.hpp"
#include "frame_stats.hpp"

#include <anvil/anvil.hpp>

#include <string>

namespace tongs {

// The handle the frames are heard through: the `reads` module of plugin.toml, which does not affect
// gameplay, so Anvil never suspends it. From Anvil 1.29 a suspended plugin hears no events, so with
// the plugin's own handle every main-thread read would stop in ironman and multiplayer (docs/design.md,
// "Ironman and multiplayer"). `is_module` is false when the player turned the module off, or Anvil
// does not give it: then it is `host` itself.
struct FrameHost {
    anvil::Host host;
    bool is_module = false;
};
FrameHost FrameHostOf(const anvil::Host& host);

// Outer frames come from anvil-game (docs/design.md, "Dispatcher"): it hooks
// the frame function 0x14C25A0(app, outer) and, after each frame of the main
// loop on the main thread while the game is not quitting, publishes
// anvil-game.frame with the game's frame counter. Tongs runs the dispatcher's
// queue in that event and counts the frame.
//
// Returns an error text, or an empty string on success. Call while loading.
std::string SubscribeOuterFrames(const anvil::Host& host, Dispatcher* dispatcher, FrameStats* stats);

// Nested frames (outer = 0, drawn from inside a game update or a save load)
// are not reported by anvil-game. Tongs counts them with a mid hook at their
// only call site (symbols.toml `nested_frame`), for `frames`.
//
// Returns an error text, or an empty string on success. Call while loading.
std::string CountNestedFrames(const anvil::Host& host, FrameStats* stats);

}  // namespace tongs
