# modSynth v1.0 - Vintage Analog Synthesizer for DecentSampler

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![DecentSampler](https://img.shields.io/badge/DecentSampler-Compatible-green.svg)](https://www.decentsamples.com/)
[![Version](https://img.shields.io/badge/Version-1.0-blue.svg)](../../releases)

A warm, vintage-inspired modular synthesizer plugin for DecentSampler, recreating the classic sound and workflow of 1970s analog synthesizers with 10 factory presets.

![modSynth Interface](modSynth_v1.jpg)

## Features

### Sound Sources
- **3 Oscillators (VCOs)** with saw, square, and triangle waves
- **Frequency Modulation (FM)** and **Hard Sync** capabilities
- **LFO** with multiple waveforms including sample & hold
- **Noise Generator** (white and pink noise)

### Sound Shaping
- **Vintage-style Filter** with cutoff and resonance
- **907 Filter Bank** for classic Moog character
- **Dual Envelopes** (Filter and Amplitude)
- **Real-time Modulation** with LFO

### Effects
- Analog-style **Drive** for warmth
- **Reverb** and **Delay** for space
- **Chorus** for width and thickness
- **Compressor** for punch
- **Ring Modulation** for metallic tones

### Factory Presets
- **10 Factory Presets** showcasing different sonic capabilities
- **Various sound types** from classic leads to experimental textures
- **Preset settings** demonstrating different synthesis techniques

## Quick Start

### For Users (Just Want to Play)

1. **Download DecentSampler** (free): https://www.decentsamples.com/downloads/
2. **Download the Library**: Get `modSynth.dslibrary` from the [Releases](../../releases) page
3. **Install**: Copy the library file to your DecentSampler libraries folder
4. **Play**: Load modSynth in DecentSampler and start playing!

### For Developers (Want to Modify)

1. **Clone the repository**:
   ```bash
   git clone https://github.com/perniemann/modSynth.git
   cd modSynth
   ```

2. **Set up Python environment**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Generate samples and UI**:
   ```bash
   python generate_samples.py    # Generate audio samples
   python generate_panel.py      # Generate UI graphics
   ```

4. **Test in DecentSampler**: Load the generated library from `modSynth/`

## Project Structure

```
modSynth/
├── modSynth/                        # Complete DecentSampler library
│   ├── modSynth.dspreset            # Main instrument definition
│   ├── presets/                     # 10 professional presets
│   ├── Samples/                     # Generated audio samples
│   ├── Resources/                   # Generated UI graphics
│   └── DSLibraryInfo.xml            # Library metadata
├── generate_samples.py              # Audio sample generator
├── generate_panel.py                # UI graphics generator
├── requirements.txt                 # Python dependencies
├── modSynth_v1.jpg                  # Interface screenshot
└── README.md                        # This file
```

## Development

### Audio Sample Generation

The `generate_samples.py` script creates band-limited waveforms:

- **Band-limited synthesis** prevents aliasing
- **Multiple waveform types**: saw, square, triangle, sine, noise
- **Modulation variants**: FM synthesis and hard sync
- **Audio format**: 44.1kHz, 16-bit WAV files

### UI Graphics Generation

The `generate_panel.py` script creates 1970s-style metal panels:

- **Materials**: Brushed aluminum, anodized finishes, satin steel
- **Textures**: Grain patterns, aging effects, subtle beveling
- **LEDs**: Bezels and phosphor colors
- **CRT displays**: Vintage oscilloscope-style envelope visualization

### Customization

Want to modify the synthesizer? Here's how:

1. **Change waveforms**: Edit `generate_samples.py` to add new wave types
2. **Modify UI**: Edit `generate_panel.py` to change the visual style
3. **Add parameters**: Edit `modSynth.dspreset` to add new controls
4. **Regenerate**: Run the generation scripts to update the library

## Factory Presets

modSynth v1.0 includes 10 presets that showcase different synthesizer capabilities:

### 1. Classic Lead
*Analog lead sound*
- Thick saw waves with subtle detuning
- Moog-style filter sweep
- Suitable for solos and melodic lines

### 2. Deep Bass
*Electronic bass*
- Sub-fundamental with upper harmonics
- Tight filter envelope
- Good for electronic music and hip-hop

### 3. Lush Pad
*Evolving textures*
- Three-oscillator unison with FM
- Slow LFO modulation
- Reverb and chorus effects

### 4. Acid Squelch
*Acid house sound*
- Single saw wave through resonant filter
- Envelope modulation
- TB-303 style squelch

### 5. FM Bell
*Frequency modulation tones*
- FM synthesis
- Metallic harmonic content
- Good for leads and arpeggios

### 6. Sync Lead
*Hard sync tones*
- VCO hard sync for harmonic content
- Filter with resonance
- Aggressive lead sounds

### 7. Ring Mod Pluck
*Percussive metallic tones*
- Ring modulation for metallic character
- Quick envelope decay
- Textural sounds

### 8. Sweeping Arp
*Moving filter sequences*
- LFO modulation
- 907 filter bank
- Good for arpeggiated sequences

### 9. Noise Texture
*Experimental soundscapes*
- Noise generator as primary source
- Effects processing
- Ambient and experimental sounds

### 10. Fat Unison
*Unison sound*
- All three VCOs in unison
- Subtle detuning for width
- Analog supersaw sound

## Usage Guide

### Basic Sound Design

**Bass Sounds:**
- Use VCO1 with sawtooth wave
- Lower filter cutoff (30%)
- Add filter resonance (40-60%)
- Short filter envelope attack

**Lead Sounds:**
- Mix VCO1 + VCO2
- Higher filter cutoff (60-80%)
- Add LFO modulation to filter
- Use filter envelope for expression

**Pad Sounds:**
- Use all three VCOs with different settings
- Long attack and release times
- Add chorus and reverb

### MIDI Control

modSynth works with most MIDI controllers out of the box. The 8 most important controls are automatically mapped:

1. VCO1 Frequency
2. VCO1 Wave Mix
3. VCO2 Frequency
4. **Filter Cutoff** (most important!)
5. Filter Resonance
6. LFO Rate
7. Reverb Amount
8. Filter Envelope Amount

## Technical Specifications

- **Version**: 1.0.0 (June 2025)
- **Sample Rate**: 44.1 kHz
- **Bit Depth**: 16-bit
- **Format**: DecentSampler (.dspreset)
- **Presets**: 10 factory presets
- **Requirements**: DecentSampler 1.6.0+ (free plugin)
- **Platform**: Windows, macOS, Linux
- **Host**: VST, AU, AAX, Standalone

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Test with DecentSampler
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Inspired by classic Moog modular synthesizers
- Built for the [DecentSampler](https://www.decentsamples.com/) community

## Support

- **Issues**: Use the [GitHub Issues](../../issues) page
- **Discussions**: Join the [Discussions](../../discussions) section
