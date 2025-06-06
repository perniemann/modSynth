# Changelog

All notable changes to the modSynth project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [v1.0.0] - 2025-06-06

### Added
- Initial release of modSynth vintage analog synthesizer
- Complete DecentSampler library with authentic 1970s-style interface
- Three VCOs (Voltage Controlled Oscillators) with multiple waveforms
- Frequency Modulation (FM) and Hard Sync capabilities
- LFO with sine, saw, square, triangle, and sample & hold waveforms
- White and pink noise generators
- Vintage-style filter with cutoff and resonance controls
- 907 Filter Bank for classic Moog character
- Dual envelopes (Filter and Amplitude) with ADSR controls
- Effects suite:
  - Analog-style Drive
  - Reverb and Delay
  - Chorus for width and thickness
  - Compressor
  - Ring Modulation
- Metal panel UI with materials and textures
- CRT-style envelope displays
- MIDI controller support with 8 key parameters mapped
- Python-based sample and UI generation system
- Band-limited audio samples (44.1kHz, 16-bit)
- Documentation and user guide
- 10 factory presets showcasing different synthesis techniques

### Technical Features
- Band-limited synthesis prevents aliasing
- Dithering for 16-bit conversion
- Metal texture generation with multiple material variants
- Anti-aliased graphics with proper scaling
- DecentSampler library format (.dslibrary) support

### Documentation
- Complete user manual with sound design tutorials
- Technical documentation for developers
- Installation and setup guides
- MIDI controller compatibility information

---

**Legend:**
- `Added` for new features
- `Changed` for changes in existing functionality
- `Deprecated` for soon-to-be removed features
- `Removed` for now removed features
- `Fixed` for any bug fixes
- `Security` for vulnerability fixes 