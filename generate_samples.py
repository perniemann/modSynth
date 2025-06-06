"""
modSynth v1.0 Audio Sample Generator
===================================

Generates all audio samples needed for the modSynth synthesizer.
Creates high-quality waveforms with proper anti-aliasing and looping.

Generates:
- VCO waveforms (saw, square, triangle) with FM and sync variants
- LFO waveforms for modulation
- Noise sources (white and pink)
"""

import numpy as np
from scipy.io import wavfile
import os

# Audio settings
SAMPLE_RATE = 44100   # Standard audio sample rate
BIT_DEPTH = 16        # 16-bit for DecentSampler compatibility
DURATION = 2.0        # 2 seconds per sample

# Frequencies
BASE_FREQ = 440.0     # A4 note
LFO_FREQ = 2.0        # LFO speed
FM_FREQ = 5.0         # FM modulation frequency
FM_AMOUNT = 0.5       # FM depth
SYNC_FREQ = BASE_FREQ * 1.5  # Hard sync frequency

# Anti-aliasing
MAX_HARMONICS = 20    # Prevents aliasing

def create_directory(path):
    """
    Create directory if it doesn't exist
    
    Args:
        path: Directory path to create
    """
    if not os.path.exists(path):
        os.makedirs(path)

def band_limited_sawtooth(phase, max_harmonics=MAX_HARMONICS):
    """
    Generate band-limited sawtooth wave using additive synthesis
    
    Args:
        phase: Phase array in radians
        max_harmonics: Maximum number of harmonics to include
        
    Returns:
        Band-limited sawtooth wave
    """
    samples = np.zeros_like(phase, dtype=np.float32)
    for n in range(1, max_harmonics + 1):
        samples += (-1)**(n+1) * np.sin(n * phase) / n
    return samples * (2/np.pi)

def band_limited_square(phase, max_harmonics=MAX_HARMONICS):
    """
    Generate band-limited square wave using additive synthesis
    
    Args:
        phase: Phase array in radians
        max_harmonics: Maximum number of harmonics to include
        
    Returns:
        Band-limited square wave
    """
    samples = np.zeros_like(phase, dtype=np.float32)
    for n in range(1, max_harmonics + 1, 2):  # Only odd harmonics
        samples += np.sin(n * phase) / n
    return samples * (4/np.pi)

def band_limited_triangle(phase, max_harmonics=MAX_HARMONICS):
    """
    Generate band-limited triangle wave using additive synthesis
    
    Args:
        phase: Phase array in radians
        max_harmonics: Maximum number of harmonics to include
        
    Returns:
        Band-limited triangle wave
    """
    samples = np.zeros_like(phase, dtype=np.float32)
    for n in range(1, max_harmonics + 1, 2):  # Only odd harmonics
        samples += (-1)**((n-1)//2) * np.sin(n * phase) / (n*n)
    return samples * (8/(np.pi*np.pi))

def generate_waveform(frequency, duration, sample_rate, waveform_type, sync_freq=None, fm_freq=None, fm_amount=0):
    """
    Generate audio samples for various waveform types
    
    Uses optimized numpy operations to create high-quality, band-limited audio samples
    with optional FM and hard sync functionality.
    
    Args:
        frequency: Base frequency in Hz
        duration: Sample duration in seconds
        sample_rate: Sample rate in Hz
        waveform_type: Type of waveform ('saw', 'square', 'triangle', 'sine', 
                       'noise_white', 'noise_pink', or 'sample_hold')
        sync_freq: Optional frequency for hard sync (creates harmonics)
        fm_freq: Optional modulation frequency for FM synthesis
        fm_amount: Depth of FM modulation (0-1)
        
    Returns:
        Numpy array of normalized float samples
    """
    # Pre-calculate array size for better memory allocation
    num_samples = int(sample_rate * duration)
    t = np.linspace(0, duration, num_samples, endpoint=False, dtype=np.float32)
    
    # Calculate base phase
    base_phase = 2 * np.pi * frequency * t
    
    # Apply FM modulation if specified
    if fm_freq is not None and fm_amount > 0:
        # Proper FM synthesis: frequency deviation = fm_amount * fm_freq
        freq_deviation = fm_amount * fm_freq
        instantaneous_freq = frequency + freq_deviation * np.sin(2 * np.pi * fm_freq * t)
        # Integrate frequency to get phase
        phase = 2 * np.pi * np.cumsum(instantaneous_freq) / sample_rate
    else:
        phase = base_phase
    
    # Handle hard sync properly
    if sync_freq is not None:
        sync_phase = 2 * np.pi * sync_freq * t
        # Find sync reset points (where sync oscillator crosses zero going positive)
        sync_crossings = np.diff(np.floor(sync_phase / (2 * np.pi))) > 0
        sync_indices = np.where(sync_crossings)[0] + 1
        
        # Reset phase at sync points while maintaining continuity
        if len(sync_indices) > 0:
            phase_segments = np.split(phase, sync_indices)
            for i, segment in enumerate(phase_segments):
                if i > 0:  # Don't modify the first segment
                    segment -= segment[0]  # Reset to start from 0
            phase = np.concatenate(phase_segments)
    
    # Generate waveforms using band-limited synthesis
    if waveform_type == 'saw':
        samples = band_limited_sawtooth(phase)
    
    elif waveform_type == 'square':
        samples = band_limited_square(phase)
    
    elif waveform_type == 'triangle':
        samples = band_limited_triangle(phase)
    
    elif waveform_type == 'sine':
        samples = np.sin(phase)
    
    elif waveform_type == 'noise_white':
        # Use normal distribution for better spectral characteristics
        samples = np.random.normal(0, 0.3, num_samples).astype(np.float32)
    
    elif waveform_type == 'noise_pink':
        samples = generate_pink_noise(num_samples)
    
    elif waveform_type == 'sample_hold':
        # Optimized sample & hold: repeat random values at frequency intervals
        if frequency > 0:
            hold_duration = max(1, int(sample_rate / frequency))
            num_values = int(np.ceil(num_samples / hold_duration))
            values = np.random.uniform(-1, 1, num_values)
            samples = np.repeat(values, hold_duration)[:num_samples].astype(np.float32)
        else:
            samples = np.zeros(num_samples, dtype=np.float32)
    
    else:
        samples = np.zeros(num_samples, dtype=np.float32)
    
    # Soft normalize to prevent clipping while maintaining dynamics
    max_abs = np.max(np.abs(samples))
    if max_abs > 0.95:  # Only normalize if close to clipping
        samples *= 0.95 / max_abs
    
    return samples

def generate_pink_noise(length):
    """
    Generate pink noise (1/f noise) with proper spectral shaping
    
    Pink noise has equal energy per octave, giving it a warmer sound than white noise.
    Uses the Voss-McCartney algorithm for accurate 1/f^0.5 spectrum.
    
    Args:
        length: Number of samples to generate
        
    Returns:
        Numpy array containing pink noise samples (-1 to 1 range)
    """
    # Use Voss-McCartney algorithm for better pink noise
    num_rows = 16  # Number of random walks
    array = np.zeros((num_rows, length), dtype=np.float32)
    
    # Initialize with random values
    array[:, 0] = np.random.random(num_rows) - 0.5
    
    # Generate using different update rates for each row
    for i in range(1, length):
        array[:, i] = array[:, i-1]
        for j in range(num_rows):
            if i % (2**j) == 0:
                array[j, i] = np.random.random() - 0.5
    
    # Sum all rows and normalize
    pink = np.sum(array, axis=0)
    pink = pink / np.std(pink) * 0.15  # Scale to reasonable level
    
    return np.clip(pink, -1, 1).astype(np.float32)

def save_wav(samples, filename, sample_rate=44100):
    """
    Save audio samples as WAV file with proper 16-bit integer format for DecentSampler compatibility
    
    Args:
        samples: Numpy array of audio samples
        filename: Output filename
        sample_rate: Sample rate in Hz (default: 44100)
    """
    # Ensure the samples are in the [-1, 1] range
    samples = np.clip(samples, -1, 1)
    
    # Add subtle dither to prevent quantization noise in 16-bit conversion
    dither = np.random.triangular(-1, 0, 1, len(samples)) * (1/2**17)  # 16-bit dither
    samples = samples + dither
    
    # Final clip after dithering
    samples = np.clip(samples, -1, 1)
    
    # Convert to 16-bit integer for DecentSampler compatibility
    samples_16bit = (samples * 32767).astype(np.int16)
    
    # Save as 16-bit integer WAV
    wavfile.write(filename, sample_rate, samples_16bit)

def main():
    """
    Main function to generate all required samples for ModSynth
    
    Generates and saves:
    - VCO waveforms (saw, square, triangle) with FM and sync variants
    - LFO waveforms for modulation
    - Noise sources (white, pink)
    """
    # Create samples directory
    samples_dir = "modSynth/Samples"
    create_directory(samples_dir)
    
    # Pre-define waveform configurations for better organization
    waveform_configs = {
        'vco1': {
            'waveforms': ['saw', 'square', 'triangle'],
            'variants': [
                {'suffix': '', 'params': {}},
                {'suffix': '_fm', 'params': {'fm_freq': FM_FREQ, 'fm_amount': FM_AMOUNT}}
            ]
        },
        'vco2': {
            'waveforms': ['saw', 'square', 'triangle'],
            'variants': [
                {'suffix': '', 'params': {}},
                {'suffix': '_sync', 'params': {'sync_freq': SYNC_FREQ}}
            ]
        },
        'lfo': {
            'waveforms': ['sine', 'saw', 'square', 'triangle', 'sample_hold'],
            'variants': [{'suffix': '', 'params': {}}]
        }
    }
    
    # Generate oscillator waveforms
    for osc_type, config in waveform_configs.items():
        for waveform in config['waveforms']:
            for variant in config['variants']:
                samples = generate_waveform(
                    frequency=LFO_FREQ if osc_type == 'lfo' else BASE_FREQ,
                    duration=DURATION,
                    sample_rate=SAMPLE_RATE,
                    waveform_type=waveform,
                    **variant['params']
                )
                filename = f"{samples_dir}/{osc_type}_{waveform}{variant['suffix']}.wav"
                save_wav(samples, filename)
    
    # Generate noise sources
    for noise_type in ['noise_white', 'noise_pink']:
        samples = generate_waveform(0, DURATION, SAMPLE_RATE, noise_type)
        # Keep the full filename for proper preset compatibility
        filename = f"{samples_dir}/{noise_type}.wav"
        save_wav(samples, filename)
    
    print(f"Successfully generated all samples in {samples_dir}")

if __name__ == "__main__":
    main() 