# Listening test

The build can prove that every knob is wired to something real. It cannot hear. These thirteen steps need Decent Sampler, ears, and the volume turned down first.

1. Open `modSynth 2.dspreset`. No error appears and the whole panel shows.
2. Run **File > Developer Tools > Validate Preset**, then **VALIDATE** in the Preset Editor. Neither reports a missing file or a control under the keyboard.
3. Shrink the window to its smallest size. Every control can still be reached.
4. Hold C3. The tone is steady and in tune, and the scope moves.
5. Step through the waves of Osc 1 and Osc 2. Each must sound different; if they all sound like saws, the menus are being ignored. Tune changes the next note; Fine, on Osc 2, the one being held.
6. Turn up Osc 3. Pulse gets thinner as Shape rises; Sync tears upwards. Play from C2 to C7 and listen for low tones that do not belong.
7. Sweep the cutoff with the resonance up. It moves smoothly, and 24 dB is darker than 12 dB.
8. Move the eight faders one at a time. Each changes only its own stage.
9. Turn up To pitch, To cutoff and To shape one at a time, then push the mod wheel, which has its own 5 Hz vibrato. It stops when the wheel comes back.
10. Play a chord in Poly. In Mono every key restarts the envelopes. In Legato the pitch slides without a new attack and falls back to a key still held.
11. Switch Drive on and off, and raise each mix from zero. No setting jumps in level.
12. Set Cutoff to its lowest, then its highest, with Env to cutoff, Velocity and To cutoff full. The filter must not jump, screech or go silent.
13. Play all eight sounds, then save and reopen a DAW project. The settings come back.

If something fails, the numbers to change are in `tools/controls.py` for a control and `tools/patches.py` for a sound. Run `python build.py` afterwards.
