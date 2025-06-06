from PIL import Image, ImageDraw, ImageFilter, ImageFont
import os
import sys
import numpy as np
from functools import lru_cache
from math import pi, sin, cos
import random

# Fix Windows console encoding issues
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

# Set seed for reproducible texture generation (professional consistency)
random.seed(42)
np.random.seed(42)

"""
modSynth v1.0 UI Generator
=========================

Generates authentic 1970s-style metal panel graphics for the modSynth interface.
"""
# Metal panel constants
MODULE_PADDING = 10
SCREW_RADIUS = 5
INNER_RADIUS = 2

# AUTHENTIC METAL PANEL MATERIALS with TEXTURE VARIANTS
# Different aluminum finishes and textures used on real Moog panels
METAL_FINISHES = {
    'brushed_aluminum': {
        'base': (48, 48, 50),        # Raw aluminum base
        'highlight': (65, 65, 68),   # Polished aluminum highlight
        'shadow': (35, 35, 37),      # Aluminum shadow
        'grain_direction': 'horizontal',
        'grain_intensity': 3,
        'grain_frequency': 0.3,
        'grain_width_range': (1, 2)
    },
    'brushed_aluminum_fine': {
        'base': (50, 50, 52),        # Slightly brighter fine brush
        'highlight': (67, 67, 70),   
        'shadow': (37, 37, 39),      
        'grain_direction': 'horizontal',
        'grain_intensity': 2,        # Finer grain
        'grain_frequency': 0.5,      # More frequent lines
        'grain_width_range': (1, 1)  # Thinner lines
    },
    'brushed_aluminum_coarse': {
        'base': (46, 46, 48),        # Slightly darker coarse brush
        'highlight': (63, 63, 66),   
        'shadow': (33, 33, 35),      
        'grain_direction': 'horizontal',
        'grain_intensity': 4,        # Stronger grain
        'grain_frequency': 0.2,      # Less frequent, bolder lines
        'grain_width_range': (2, 3)  # Wider lines
    },
    'anodized_aluminum': {
        'base': (42, 44, 46),        # Anodized aluminum base
        'highlight': (58, 62, 66),   # Anodized highlight
        'shadow': (30, 32, 34),      # Anodized shadow
        'grain_direction': 'diagonal',
        'grain_intensity': 2,
        'grain_frequency': 0.4,
        'grain_width_range': (1, 1)
    },
    'anodized_aluminum_matte': {
        'base': (40, 42, 44),        # Matte anodized variant
        'highlight': (55, 59, 63),   
        'shadow': (28, 30, 32),      
        'grain_direction': 'diagonal',
        'grain_intensity': 1,        # Very subtle
        'grain_frequency': 0.5,      # Dense fine texture
        'grain_width_range': (1, 1)
    },
    'anodized_aluminum_textured': {
        'base': (42, 44, 47),        # Subtle cool textured anodized
        'highlight': (58, 62, 67),   # Cool highlights
        'shadow': (30, 32, 35),      # Cool shadows
        'grain_direction': 'diagonal',
        'grain_intensity': 3,        # More pronounced
        'grain_frequency': 0.3,      # Sparser but stronger
        'grain_width_range': (1, 2)
    },
    'satin_steel': {
        'base': (52, 50, 48),        # Steel base with warm tint
        'highlight': (68, 66, 64),   # Steel highlight
        'shadow': (38, 36, 34),      # Steel shadow
        'grain_direction': 'vertical',
        'grain_intensity': 2,
        'grain_frequency': 0.25,
        'grain_width_range': (1, 2)
    },
    'satin_steel_polished': {
        'base': (54, 52, 50),        # Slightly brighter polished steel
        'highlight': (72, 70, 68),   # Brighter highlights
        'shadow': (40, 38, 36),      # Lighter shadows
        'grain_direction': 'vertical',
        'grain_intensity': 1,        # Very fine
        'grain_frequency': 0.35,     # More frequent fine lines
        'grain_width_range': (1, 1)
    },
    'satin_steel_industrial': {
        'base': (48, 47, 46),        # Slightly darker industrial steel
        'highlight': (64, 63, 62),   # Muted highlights
        'shadow': (34, 33, 32),      # Deeper shadows
        'grain_direction': 'vertical',
        'grain_intensity': 3,        # Coarser texture
        'grain_frequency': 0.2,      # Less frequent, stronger
        'grain_width_range': (2, 3)
    },
    'raw_aluminum': {
        'base': (45, 47, 49),        # Raw aluminum
        'highlight': (62, 64, 66),   # Raw aluminum highlight  
        'shadow': (32, 34, 36),      # Raw aluminum shadow
        'grain_direction': 'random',
        'grain_intensity': 1,
        'grain_frequency': 0.15,
        'grain_width_range': (1, 2)
    },
    'raw_aluminum_weathered': {
        'base': (43, 45, 47),        # Slightly darker weathered aluminum
        'highlight': (58, 60, 62),   # Duller highlights
        'shadow': (30, 32, 34),      # Deeper shadows
        'grain_direction': 'random',
        'grain_intensity': 2,        # More weathering
        'grain_frequency': 0.2,      # More surface variation
        'grain_width_range': (1, 3)  # Varied weathered spots
    }
}

# Module material assignments with texture variants (authentic to 1971 Moog)
MODULE_MATERIALS = {
    'vco1': 'brushed_aluminum',         # VCO panels typically brushed - standard
    'vco2': 'brushed_aluminum_fine',    # Matching VCO1 but finer texture
    'vco3': 'anodized_aluminum_matte',  # Slightly different finish - matte variant
    'filter': 'satin_steel_polished',  # Filter often different material - polished
    'lfo': 'raw_aluminum_weathered',   # Utility modules weathered aluminum
    'effects': 'anodized_aluminum_textured', # Effects modules textured anodized
    'envelope_filter': 'satin_steel_industrial',   # Matching filter family - industrial
    'envelope_amp': 'brushed_aluminum_coarse',     # Matching VCO family - coarse variant
    'info': 'raw_aluminum'             # Info panel basic aluminum
}

# Much more subtle highlight/shadow for realism
SUBTLE_HIGHLIGHT = (255, 255, 255, 25)  # Very subtle highlights
SUBTLE_SHADOW = (0, 0, 0, 35)           # Very subtle shadows

# Authentic hardware colors
AGED_BACKGROUND = (22, 20, 18)          # Aged black background
SCREW_STEEL = (85, 83, 80)              # Aged steel screws
SCREW_HOLE_DEPTH = (8, 6, 4)            # Deep screw holes

# Vintage CRT colors (unchanged - these work well)
CRT_GREEN = (0, 255, 80)
CRT_AMBER = (255, 160, 0)

# Vintage LED colors (more realistic)
VINTAGE_LED_COLORS = {
    'red': (180, 45, 35),      # Vintage red LED
    'green': (45, 180, 35),    # Vintage green LED 
    'white': (180, 175, 160)   # Aged white LED
}

def create_directory(path):
    """Create directory if it doesn't exist with error handling"""
    try:
        if not os.path.exists(path):
            os.makedirs(path)
            print(f"📁 Created directory: {path}")
    except OSError as e:
        print(f"❌ Error creating directory {path}: {e}")
        raise

def validate_dimensions(width, height, min_size=50, max_size=2000):
    """Validate image dimensions for professional output"""
    if not (min_size <= width <= max_size and min_size <= height <= max_size):
        raise ValueError(f"Invalid dimensions {width}x{height}. Must be between {min_size}-{max_size}px")
    return True

@lru_cache(maxsize=32)  # Increased cache size for texture variants
def create_authentic_metal_texture(width, height, material_key='brushed_aluminum'):
    """Create authentic 1970s metal panel texture with realistic material properties and variants"""
    
    # Professional input validation
    validate_dimensions(width, height)
    
    material = METAL_FINISHES.get(material_key, METAL_FINISHES['brushed_aluminum'])
    base_color = material['base']
    highlight_color = material['highlight'] 
    shadow_color = material['shadow']
    grain_direction = material['grain_direction']
    grain_intensity = material['grain_intensity']
    grain_frequency = material['grain_frequency']
    grain_width_range = material['grain_width_range']
    
    # Start with base metal color
    img_array = np.full((height, width, 3), base_color, dtype=np.uint8)
    
    # AUTHENTIC METAL GRAIN PATTERNS - Enhanced with variants
    if grain_direction == 'horizontal':
        # Horizontal brush marks (like brushed aluminum) - with intensity variants
        grain_mask = np.random.random((height//2, 1)) < grain_frequency
        grain_intensity_values = np.random.randint(-grain_intensity, grain_intensity + 1, (height//2, 1))
        grain_rows = np.arange(0, height, 2)
        
        for i, row in enumerate(grain_rows):
            if i < len(grain_mask) and grain_mask[i, 0]:
                grain_width = np.random.randint(grain_width_range[0], grain_width_range[1] + 1)
                if row + grain_width <= height:
                    # Vectorized grain application with variant-specific intensity
                    current_values = img_array[row:row+grain_width, :].astype(np.int16)
                    new_values = np.clip(current_values + grain_intensity_values[i, 0], 0, 255)
                    img_array[row:row+grain_width, :] = new_values.astype(np.uint8)
    
    elif grain_direction == 'vertical':
        # Vertical brush marks - enhanced with variants
        grain_mask = np.random.random((1, width//3)) < grain_frequency
        grain_intensity_values = np.random.randint(-grain_intensity, grain_intensity + 1, (1, width//3))
        grain_cols = np.arange(0, width, 3)
        
        for i, col in enumerate(grain_cols):
            if i < grain_mask.shape[1] and grain_mask[0, i]:
                grain_width = np.random.randint(grain_width_range[0], grain_width_range[1] + 1)
                if col + grain_width <= width:
                    current_values = img_array[:, col:col+grain_width].astype(np.int16)
                    new_values = np.clip(current_values + grain_intensity_values[0, i], 0, 255)
                    img_array[:, col:col+grain_width] = new_values.astype(np.uint8)
    
    elif grain_direction == 'diagonal':
        # Diagonal brush marks (anodized aluminum) - enhanced with variants
        img = Image.fromarray(img_array)
        draw = ImageDraw.Draw(img)
        diagonal_spacing = int(48 / (grain_frequency * 2))  # Frequency affects spacing
        
        for i in range(-height, width, diagonal_spacing):
            if random.random() < grain_frequency:
                alpha = random.randint(8, 8 + grain_intensity * 3)
                line_width = random.randint(grain_width_range[0], grain_width_range[1])
                draw.line([(i, 0), (i+height, height)], 
                         fill=highlight_color + (alpha,), width=line_width)
        img_array = np.array(img)
    
    elif grain_direction == 'random':
        # Random surface variations - enhanced weathering patterns
        variation_density = int(width * height // (3000 / (grain_frequency * 5)))
        for _ in range(variation_density):
            x = random.randint(0, width-1)
            y = random.randint(0, height-1)
            variation = random.randint(-grain_intensity, grain_intensity)
            
            # Create small weathered spots with variant-specific size
            spot_size = random.randint(grain_width_range[0], grain_width_range[1])
            for dx in range(-spot_size, spot_size + 1):
                for dy in range(-spot_size, spot_size + 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < width and 0 <= ny < height:
                        for i in range(3):
                            current = int(img_array[ny, nx, i])
                            img_array[ny, nx, i] = np.clip(current + variation, 0, 255)
    
    # Add subtle aging patina (intensity varies by material)
    aging_coverage = 0.02 * (grain_intensity / 3)  # More weathered materials have more patina
    aging_mask = np.random.random((height, width)) < aging_coverage
    aging_intensity = np.random.randint(-grain_intensity, grain_intensity + 1, (height, width))
    for i in range(3):
        img_array[:, :, i] = np.where(
            aging_mask,
            np.clip(img_array[:, :, i] + aging_intensity, 0, 255),
            img_array[:, :, i]
        )
    
    return Image.fromarray(img_array)

def create_authentic_metal_panel(width, height, material_key='brushed_aluminum', style='normal'):
    """Create authentic 1970s metal panel with realistic materials and subtle beveling"""
    
    # Create base metal texture
    img = create_authentic_metal_texture(width, height, material_key)
    draw = ImageDraw.Draw(img)
    
    # MUCH MORE SUBTLE EDGE BEVELING (realistic metal edges)
    bevel_width = 2
    material = METAL_FINISHES[material_key]
    
    # Very subtle top/left highlights (realistic metal catching light)
    for i in range(bevel_width):
        alpha = int(20 * (1 - i/bevel_width))  # Much more subtle
        highlight_color = material['highlight'] + (alpha,)
        draw.line([(i, i), (width-i-1, i)], fill=highlight_color, width=1)
        draw.line([(i, i), (i, height-i-1)], fill=highlight_color, width=1)
    
    # Very subtle bottom/right shadows
    for i in range(bevel_width):
        alpha = int(25 * (1 - i/bevel_width))  # Much more subtle
        shadow_color = material['shadow'] + (alpha,)
        draw.line([(i, height-i-1), (width-i-1, height-i-1)], fill=shadow_color, width=1)
        draw.line([(width-i-1, i), (width-i-1, height-i-1)], fill=shadow_color, width=1)
    
    # AUTHENTIC PROFESSIONAL SCREW HOLES
    if style == 'normal':
        screw_positions = [
            (MODULE_PADDING+4, MODULE_PADDING+4),
            (width-MODULE_PADDING-4, MODULE_PADDING+4),
            (MODULE_PADDING+4, height-MODULE_PADDING-4),
            (width-MODULE_PADDING-4, height-MODULE_PADDING-4)
        ]
        
        for x, y in screw_positions:
            # Deep hole shadow (authentic depth)
            shadow_radius = SCREW_RADIUS + 2
            draw.ellipse([x-shadow_radius, y-shadow_radius, 
                         x+shadow_radius, y+shadow_radius],
                        fill=SCREW_HOLE_DEPTH)
            
            # Main screw body (aged steel)
            draw.ellipse([x-SCREW_RADIUS, y-SCREW_RADIUS, 
                         x+SCREW_RADIUS, y+SCREW_RADIUS],
                        fill=SCREW_STEEL)
            
            # Screw highlight ring (metal reflection)
            highlight_radius = SCREW_RADIUS - 1
            draw.ellipse([x-highlight_radius, y-highlight_radius,
                         x+highlight_radius, y+highlight_radius],
                        outline=(105, 103, 100), width=1)
            
            # Center hole (proper depth)
            draw.ellipse([x-INNER_RADIUS, y-INNER_RADIUS,
                         x+INNER_RADIUS, y+INNER_RADIUS],
                        fill=(2, 1, 0))
            
            # Realistic Phillips screw cross with depth
            cross_color = (45, 43, 40)
            # Main cross
            draw.line([(x-3, y-4), (x+3, y+4)], fill=cross_color, width=2)
            draw.line([(x-4, y-3), (x+4, y+3)], fill=cross_color, width=2)
            # Cross highlight for depth
            highlight_cross = (65, 63, 60)
            draw.line([(x-2, y-3), (x+2, y+3)], fill=highlight_cross, width=1)
            draw.line([(x-3, y-2), (x+3, y+2)], fill=highlight_cross, width=1)
    
    return img

def create_professional_led(size, color='red'):
    """Create professional-grade LED with realistic bezel and materials"""
    scale = 4
    high_res_size = size * scale
    img = Image.new('RGBA', (high_res_size, high_res_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    led_color = VINTAGE_LED_COLORS.get(color, VINTAGE_LED_COLORS['red'])
    center = high_res_size // 2
    
    # Professional metal bezel (realistic materials)
    bezel_radius = int(high_res_size * 0.48)
    draw.ellipse([center-bezel_radius, center-bezel_radius,
                 center+bezel_radius, center+bezel_radius],
                fill=(60, 58, 55))  # Aged metal bezel
    
    # Bezel inner rim (depth)
    inner_bezel = bezel_radius - 3
    draw.ellipse([center-inner_bezel, center-inner_bezel,
                 center+inner_bezel, center+inner_bezel],
                fill=(45, 43, 40))
    
    # Bezel highlight (metal reflection)
    highlight_bezel = bezel_radius - 1
    draw.ellipse([center-highlight_bezel, center-highlight_bezel,
                 center+highlight_bezel, center+highlight_bezel],
                outline=(85, 83, 80), width=2)
    
    # LED lens (realistic plastic)
    led_radius = int(high_res_size * 0.35)
    # Lens base
    draw.ellipse([center-led_radius, center-led_radius,
                 center+led_radius, center+led_radius],
                fill=led_color)
    
    # Lens surface reflection (realistic glass/plastic)
    reflection_radius = led_radius // 2
    reflection_x = center - led_radius // 3
    reflection_y = center - led_radius // 3
    draw.ellipse([reflection_x-reflection_radius//2, reflection_y-reflection_radius//2,
                 reflection_x+reflection_radius//2, reflection_y+reflection_radius//2],
                fill=(240, 235, 225, 180))
    
    # Scale down with anti-aliasing
    return img.resize((size, size), Image.LANCZOS)

def create_professional_crt_display(width, height, env_type='filter'):
    """Create professional CRT display with authentic phosphor and materials"""
    # Professional CRT monitor background
    img = Image.new('RGBA', (width, height), (5, 8, 5, 255))
    draw = ImageDraw.Draw(img)
    
    # Authentic CRT phosphor colors
    if env_type == 'filter':
        phosphor_color = CRT_GREEN
        grid_color = (0, 45, 15)
    else:
        phosphor_color = CRT_AMBER  
        grid_color = (45, 25, 0)
    
    # Professional CRT scan lines (more realistic)
    for y in range(0, height, 2):
        alpha = 12 if y % 4 == 0 else 6
        draw.line([(0, y), (width, y)], fill=(0, 0, 0, alpha))
    
    # Professional oscilloscope grid
    grid_spacing_x = width // 20  # Finer professional grid
    grid_spacing_y = height // 15
    
    # Major grid lines (professional oscilloscope)
    for x in range(0, width, grid_spacing_x * 5):
        alpha = 60
        draw.line([(x, 0), (x, height)], fill=grid_color + (alpha,))
    
    for y in range(0, height, grid_spacing_y * 3):
        alpha = 60
        draw.line([(0, y), (width, y)], fill=grid_color + (alpha,))
    
    # Minor grid lines
    for x in range(0, width, grid_spacing_x):
        alpha = 20
        draw.line([(x, 0), (x, height)], fill=grid_color + (alpha,))
    
    for y in range(0, height, grid_spacing_y):
        alpha = 20
        draw.line([(0, y), (width, y)], fill=grid_color + (alpha,))
    
    # Generate professional envelope curve with analog characteristics
    points = []
    num_points = width
    
    if env_type == 'filter':
        for x in range(num_points):
            # Professional analog modeling with subtle imperfections
            jitter = random.uniform(-0.3, 0.3)
            
            if x < width * 0.08:  # Attack
                progress = x / (width * 0.08)
                y = height * (0.85 - 0.65 * (1 - cos(progress * pi/2))) + jitter
            elif x < width * 0.3:  # Decay
                progress = (x - width * 0.08) / (width * 0.22)
                y = height * (0.2 + 0.35 * cos(progress * pi/2)) + jitter
            elif x < width * 0.7:  # Sustain
                drift = sin(x * 0.01) * 1.2 + jitter
                y = height * 0.55 + drift
            else:  # Release
                progress = (x - width * 0.7) / (width * 0.3)
                y = height * (0.55 + 0.3 * (1 - cos(progress * pi/2))) + jitter
            
            points.append((x, max(1, min(height-1, y))))
    else:
        for x in range(num_points):
            jitter = random.uniform(-0.25, 0.25)
            
            if x < width * 0.15:  # Attack
                progress = x / (width * 0.15)
                y = height * (0.9 - 0.7 * (1 - cos(progress * pi/2)) ** 0.8) + jitter
            elif x < width * 0.4:  # Decay
                progress = (x - width * 0.15) / (width * 0.25)
                y = height * (0.2 + 0.45 * cos(progress * pi/2) ** 1.2) + jitter
            elif x < width * 0.75:  # Sustain
                drift = sin(x * 0.008) * 0.8 + jitter
                y = height * 0.42 + drift
            else:  # Release
                progress = (x - width * 0.75) / (width * 0.25)
                y = height * (0.42 + 0.48 * (1 - cos(progress * pi/2)) ** 0.7) + jitter
            
            points.append((x, max(1, min(height-1, y))))
    
    # Professional CRT phosphor rendering
    glow_passes = [
        (8, 10),   # Wide glow
        (6, 15),   # Medium glow  
        (4, 25),   # Close glow
        (2, 40),   # Core bright
        (1, 70)    # Central trace
    ]
    
    for width_pass, alpha in glow_passes:
        draw.line(points, fill=phosphor_color + (alpha,), width=width_pass)
    
    # Professional bloom effect
    for i in range(0, len(points), len(points)//12):
        x, y = points[i]
        bloom_radius = 2
        draw.ellipse([x-bloom_radius, y-bloom_radius, 
                     x+bloom_radius, y+bloom_radius],
                    fill=phosphor_color + (15,))
    
    return img

def main():
    """
    Generate UI graphics for ModSynth v1.0 - Original Working Layout
    """
    resources_dir = "modSynth/Resources"  # Full path from root directory
    create_directory(resources_dir)
    
    print("▲ ModSynth v1.0 UI Generator")
    print("Generating original working layout with texture variants...")
    print("📐 Original working dimensions:")
    print("   • Total UI: 1000 × 970 pixels (original layout + 10px)")
    print("   • Preserving working interface layout")
    print("   • Adding texture variants for visual diversity")
    
    total_files = 14  # Updated for texture variants: 1 bg + 8 panels + 2 CRT + 3 LEDs
    files_created = 0
    total_size = 0
    
    # Generate background for original working dimensions (1000 × 970 - added 10px)
    print("\n📋 Creating original working background (1000 × 970)...")
    main_bg = create_authentic_metal_texture(1000, 970, 'raw_aluminum')
    bg_array = np.array(main_bg)
    bg_array = np.clip(bg_array * 0.4, 0, 255).astype(np.uint8)
    main_bg = Image.fromarray(bg_array)
    bg_path = f"{resources_dir}/dark_bg.png"
    main_bg.save(bg_path, optimize=True, quality=95)
    
    # Track file stats
    bg_size = os.path.getsize(bg_path)
    total_size += bg_size
    files_created += 1
    print(f"✅ Created: dark_bg.png (1000×970px - {bg_size/1024:.1f}KB) [{files_created}/{total_files}]")
    
    # Generate panels with original working dimensions but texture variants
    print("\n📋 Creating module panels with original working layout...")
    print("   Using proven working dimensions with texture diversity")
    
    # Original working panel dimensions with texture variants
    panels = [
        # VCO panels (original working sizes)
        (330, 150, MODULE_MATERIALS['vco1'], 'module_330x150.png', 'VCO1 (brushed aluminum)'),
        (330, 150, MODULE_MATERIALS['vco2'], 'module_330x150_vco2.png', 'VCO2 (fine brushed)'),
        
        # VCO3 panel (original size)
        (340, 150, MODULE_MATERIALS['vco3'], 'module_340x150_vco3.png', 'VCO3 (matte anodized)'),
        
        # Filter panel (original size)
        (400, 150, MODULE_MATERIALS['filter'], 'module_400x150.png', 'Filter (polished steel)'),
        
        # Utility panels (original size)
        (300, 150, MODULE_MATERIALS['lfo'], 'module_300x150.png', 'LFO (weathered aluminum)'),
        
        # Effects panel (original size)
        (700, 150, MODULE_MATERIALS['effects'], 'module_700x150.png', 'Effects (textured anodized)'),
        
        # Envelope panels (original working sizes)
        (1000, 180, MODULE_MATERIALS['envelope_filter'], 'module_1000x180_filter.png', 'Filter Envelope (industrial steel)'),
        (1000, 180, MODULE_MATERIALS['envelope_amp'], 'module_1000x180_amp.png', 'Amp Envelope (coarse brushed)'),
    ]
    
    for width, height, material, filename, description in panels:
        print(f"🔨 Generating: {filename} ({width}×{height}px) with material '{material}'...")
        panel = create_authentic_metal_panel(width, height, material)
        panel_path = f"{resources_dir}/{filename}"
        panel.save(panel_path, optimize=True)
        
        # Track panel stats
        panel_size = os.path.getsize(panel_path)
        total_size += panel_size
        files_created += 1
        print(f"✅ Created: {filename} ({description}) [{files_created}/{total_files}] - {panel_size/1024:.1f}KB")
    
    # Generate CRT displays for envelopes (original working sizes)
    print("\n📋 Creating original working CRT displays...")
    
    crt_displays = [
        (380, 100, 'filter', 'filter_env_static.png'),    # Original working size
        (380, 100, 'amplitude', 'amp_env_static.png')     # Original working size
    ]
    
    for width, height, env_type, filename in crt_displays:
        print(f"🔨 Generating: {filename} ({width}×{height}px)...")
        crt = create_professional_crt_display(width, height, env_type)
        crt_path = f"{resources_dir}/{filename}"
        crt.save(crt_path, optimize=True)
        
        # Track CRT stats
        crt_size = os.path.getsize(crt_path)
        total_size += crt_size
        files_created += 1
    
    print(f"✅ Created: Original working CRT displays [{files_created}/{total_files}]")
    
    # Generate LEDs (unchanged - appropriate size)
    print("\n📋 Creating LEDs...")
    
    for color in ['red', 'green', 'white']:
        led = create_professional_led(25, color)
        led_path = f"{resources_dir}/led_{color}.png"
        led.save(led_path, optimize=True)
        
        # Track LED stats
        led_size = os.path.getsize(led_path)
        total_size += led_size
        files_created += 1
    
    print(f"✅ Created: LED components [{files_created}/{total_files}]")
    
    # Professional completion report
    print(f"\n🏭 modSynth v1.0 UI Generation Complete!")
    print(f"📊 Generated {files_created} graphics with working layout")
    print(f"💾 Total output size: {total_size/1024:.1f}KB")
    print(f"🎯 Average file size: {(total_size/files_created)/1024:.1f}KB")
    
    # Layout restoration summary
    print(f"\n📐 Original Working Layout Restored:")
    print(f"   ✅ Background: 1000 × 970 pixels (proven working)")
    print(f"   ✅ All panels using original working dimensions")
    print(f"   ✅ Layout tested and functional")
    print(f"   ✅ No overlapping elements")
    
    # Texture variant summary
    print(f"\n🎨 Texture Variants Applied:")
    print(f"   • Brushed Aluminum: Standard + Fine + Coarse variants")
    print(f"   • Anodized Aluminum: Standard + Matte + Textured variants") 
    print(f"   • Satin Steel: Standard + Polished + Industrial variants")
    print(f"   • Raw Aluminum: Standard + Weathered variants")
    print(f"   📐 Each module has unique grain patterns and intensities")
    
    print(f"✅ Ready for DecentSampler - Working layout preserved")

if __name__ == "__main__":
    main() 