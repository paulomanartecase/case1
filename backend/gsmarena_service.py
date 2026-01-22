"""
GSMArena Scraper Service - Enhanced Version
Fetches phone specifications from GSMArena website with improved camera and button parsing
"""
import requests
from bs4 import BeautifulSoup
import re
import time
import logging
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass
import random

logger = logging.getLogger(__name__)

# Headers to mimic browser request - rotate user agents
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
]

def get_headers():
    return {
        'User-Agent': random.choice(USER_AGENTS),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Cache-Control': 'max-age=0',
    }

BASE_URL = "https://www.gsmarena.com"

# Simple in-memory cache
_cache = {}
CACHE_TTL = 3600  # 1 hour

def cached_request(url: str, max_retries: int = 3) -> Optional[str]:
    """Make a cached request with retry logic"""
    import time as t
    
    # Check cache
    if url in _cache:
        cached_time, content = _cache[url]
        if t.time() - cached_time < CACHE_TTL:
            return content
    
    # Make request with retries
    for attempt in range(max_retries):
        try:
            # Add delay between requests
            if attempt > 0:
                time.sleep(2 ** attempt)  # Exponential backoff
            
            response = requests.get(url, headers=get_headers(), timeout=15)
            
            if response.status_code == 429:
                logger.warning(f"Rate limited, waiting... (attempt {attempt + 1})")
                time.sleep(5 * (attempt + 1))
                continue
                
            response.raise_for_status()
            
            # Cache successful response
            _cache[url] = (t.time(), response.text)
            return response.text
            
        except requests.exceptions.RequestException as e:
            logger.warning(f"Request failed (attempt {attempt + 1}): {e}")
            if attempt == max_retries - 1:
                raise
    
    return None

# Camera layout patterns based on real phone designs
CAMERA_LAYOUTS = {
    # Apple - square module top-left
    "Apple": {
        "default": {"layout": "square", "x": 15, "y": 8},
        "Pro": {"layout": "square", "x": 15, "y": 8},
        "Pro Max": {"layout": "square", "x": 15, "y": 8},
    },
    # Samsung - vertical strip top-left (S series) or center (A series)
    "Samsung": {
        "default": {"layout": "vertical", "x": 15, "y": 8},
        "Galaxy S": {"layout": "vertical", "x": 15, "y": 5},
        "Galaxy A": {"layout": "vertical", "x": 15, "y": 8},
        "Galaxy Z Fold": {"layout": "vertical", "x": 15, "y": 8},
        "Galaxy Z Flip": {"layout": "vertical", "x": 50, "y": 8},
    },
    # Google Pixel - horizontal bar across top
    "Google": {
        "default": {"layout": "horizontal", "x": 50, "y": 6},
        "Pixel": {"layout": "horizontal", "x": 50, "y": 6},
    },
    # Xiaomi - varies by series
    "Xiaomi": {
        "default": {"layout": "vertical", "x": 15, "y": 8},
        "Redmi Note": {"layout": "vertical", "x": 15, "y": 8},
        "Mi": {"layout": "square", "x": 15, "y": 10},
        "14 Ultra": {"layout": "circular", "x": 50, "y": 15},
        "13 Ultra": {"layout": "circular", "x": 50, "y": 15},
    },
    # OnePlus - circular (recent) or vertical (older)
    "OnePlus": {
        "default": {"layout": "circular", "x": 50, "y": 12},
        "11": {"layout": "circular", "x": 15, "y": 12},
        "12": {"layout": "circular", "x": 15, "y": 12},
        "Nord": {"layout": "vertical", "x": 15, "y": 10},
    },
    # Huawei - circular module center
    "Huawei": {
        "default": {"layout": "circular", "x": 50, "y": 12},
        "P60": {"layout": "circular", "x": 50, "y": 15},
        "Mate": {"layout": "circular", "x": 50, "y": 12},
    },
    # Oppo - vertical or circular
    "Oppo": {
        "default": {"layout": "vertical", "x": 15, "y": 10},
        "Find X": {"layout": "circular", "x": 50, "y": 12},
        "Reno": {"layout": "vertical", "x": 15, "y": 10},
    },
    # Vivo - circular center
    "Vivo": {
        "default": {"layout": "circular", "x": 50, "y": 12},
        "X": {"layout": "circular", "x": 50, "y": 12},
    },
    # Realme - vertical left or circular center
    "Realme": {
        "default": {"layout": "vertical", "x": 15, "y": 10},
        "GT": {"layout": "vertical", "x": 15, "y": 8},
        "11 Pro": {"layout": "circular", "x": 50, "y": 12},
    },
    # Motorola - circular center (signature design)
    "Motorola": {
        "default": {"layout": "circular", "x": 50, "y": 12},
        "Edge": {"layout": "circular", "x": 50, "y": 10},
        "Razr": {"layout": "vertical", "x": 50, "y": 8},
    },
    # Nothing - vertical center with LED pattern
    "Nothing": {
        "default": {"layout": "vertical", "x": 50, "y": 12},
        "Phone": {"layout": "vertical", "x": 50, "y": 12},
    },
    # Sony - vertical left (classic design)
    "Sony": {
        "default": {"layout": "vertical", "x": 15, "y": 8},
        "Xperia": {"layout": "vertical", "x": 15, "y": 8},
    },
    # Asus - vertical center
    "Asus": {
        "default": {"layout": "vertical", "x": 50, "y": 12},
        "ROG": {"layout": "vertical", "x": 50, "y": 12},
        "Zenfone": {"layout": "vertical", "x": 15, "y": 10},
    },
    # POCO - similar to Xiaomi
    "POCO": {
        "default": {"layout": "vertical", "x": 15, "y": 10},
        "X": {"layout": "square", "x": 50, "y": 12},
        "F": {"layout": "vertical", "x": 15, "y": 10},
    },
    # Honor
    "Honor": {
        "default": {"layout": "circular", "x": 50, "y": 12},
        "Magic": {"layout": "circular", "x": 50, "y": 12},
    },
    # ZTE/Nubia
    "ZTE": {
        "default": {"layout": "circular", "x": 50, "y": 15},
        "nubia": {"layout": "circular", "x": 50, "y": 15},
    },
}

# Button positions vary by brand and form factor
BUTTON_POSITIONS = {
    # Most phones: power on right at ~40-50%, volume on left at ~35-45%
    "Apple": {"power_y": 50, "volume_y": 40, "power_side": "right", "volume_side": "left"},
    "Samsung": {"power_y": 45, "volume_y": 40, "power_side": "right", "volume_side": "left"},
    "Google": {"power_y": 45, "volume_y": 55, "power_side": "right", "volume_side": "right"},  # Both on right
    "Xiaomi": {"power_y": 42, "volume_y": 35, "power_side": "right", "volume_side": "right"},
    "OnePlus": {"power_y": 45, "volume_y": 40, "power_side": "right", "volume_side": "left"},
    "Huawei": {"power_y": 45, "volume_y": 40, "power_side": "right", "volume_side": "right"},
    "Oppo": {"power_y": 45, "volume_y": 40, "power_side": "right", "volume_side": "left"},
    "Vivo": {"power_y": 45, "volume_y": 40, "power_side": "right", "volume_side": "right"},
    "Realme": {"power_y": 45, "volume_y": 40, "power_side": "right", "volume_side": "left"},
    "Motorola": {"power_y": 45, "volume_y": 40, "power_side": "right", "volume_side": "left"},
    "Nothing": {"power_y": 45, "volume_y": 40, "power_side": "right", "volume_side": "left"},
    "Sony": {"power_y": 45, "volume_y": 35, "power_side": "right", "volume_side": "right"},  # Dedicated camera button
    "Asus": {"power_y": 45, "volume_y": 40, "power_side": "right", "volume_side": "right"},
    "POCO": {"power_y": 42, "volume_y": 35, "power_side": "right", "volume_side": "right"},
    "Honor": {"power_y": 45, "volume_y": 40, "power_side": "right", "volume_side": "right"},
    "ZTE": {"power_y": 45, "volume_y": 40, "power_side": "right", "volume_side": "left"},
}

@dataclass
class PhoneSpecsFromGSM:
    brand: str
    model: str
    display_name: str
    height: float
    width: float
    thickness: float
    screen_size: float
    weight: float
    num_cameras: int
    camera_layout: str
    camera_x: float
    camera_y: float
    power_button_y: float
    volume_button_y: float
    year: int
    image_url: Optional[str] = None

def search_phones(query: str) -> List[Dict]:
    """Search for phones on GSMArena"""
    try:
        search_url = f"{BASE_URL}/results.php3?sQuickSearch=yes&sName={query.replace(' ', '+')}"
        response = requests.get(search_url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        phones = []
        
        # Find all phone results
        makers = soup.find_all('div', class_='makers')
        for maker in makers:
            links = maker.find_all('a')
            for link in links:
                phone_url = link.get('href', '')
                img = link.find('img')
                name_span = link.find('span')
                
                if name_span:
                    full_name = name_span.get_text(strip=True)
                    phones.append({
                        'name': full_name,
                        'url': f"{BASE_URL}/{phone_url}" if not phone_url.startswith('http') else phone_url,
                        'image': img.get('src') if img else None
                    })
        
        return phones[:10]  # Return top 10 results
        
    except Exception as e:
        logger.error(f"Error searching GSMArena: {e}")
        return []

def get_phone_specs(phone_url: str) -> Optional[Dict]:
    """Get detailed specs for a specific phone"""
    try:
        response = requests.get(phone_url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        specs = {}
        
        # Get phone name
        name_h1 = soup.find('h1', class_='specs-phone-name-title')
        if name_h1:
            specs['name'] = name_h1.get_text(strip=True)
        
        # Get main image
        img_div = soup.find('div', class_='specs-photo-main')
        if img_div:
            img = img_div.find('img')
            if img:
                specs['image_url'] = img.get('src')
        
        # Parse specs tables - improved parsing
        spec_tables = soup.find_all('table', {'cellspacing': '0'})
        
        current_category = ""
        for table in spec_tables:
            rows = table.find_all('tr')
            for row in rows:
                # Check for category header
                th = row.find('th')
                if th and 'ttl' not in th.get('class', []):
                    current_category = th.get_text(strip=True).lower()
                
                # Get spec name and value
                ttl = row.find('td', class_='ttl')
                nfo = row.find('td', class_='nfo')
                
                if ttl and nfo:
                    key = ttl.get_text(strip=True).lower()
                    value = nfo.get_text(strip=True)
                    
                    # Store with category prefix for disambiguation
                    full_key = f"{current_category}_{key}" if current_category else key
                    specs[full_key] = value
                    specs[key] = value  # Also store without prefix for backward compatibility
        
        return specs
        
    except Exception as e:
        logger.error(f"Error fetching phone specs: {e}")
        return None

def parse_dimensions(dimension_str: str) -> Tuple[float, float, float]:
    """Parse dimension string like '165.75 x 76.68 x 8.8 mm' to (height, width, thickness)"""
    try:
        # Remove 'mm' and extra text
        dim_part = dimension_str.split('mm')[0].strip()
        parts = re.findall(r'[\d.]+', dim_part)
        if len(parts) >= 3:
            return float(parts[0]), float(parts[1]), float(parts[2])
    except:
        pass
    return 0.0, 0.0, 0.0

def parse_weight(weight_str: str) -> float:
    """Parse weight string like '209 g' to float"""
    try:
        match = re.search(r'(\d+(?:\.\d+)?)\s*g', weight_str)
        if match:
            return float(match.group(1))
    except:
        pass
    return 0.0

def parse_screen_size(display_str: str) -> float:
    """Parse screen size from display string"""
    try:
        match = re.search(r'(\d+(?:\.\d+)?)\s*(?:inches|")', display_str)
        if match:
            return float(match.group(1))
    except:
        pass
    return 0.0

def parse_year(announced_str: str) -> int:
    """Parse year from announced string"""
    try:
        match = re.search(r'20\d{2}', announced_str)
        if match:
            return int(match.group(0))
    except:
        pass
    return 2024

def count_cameras(camera_str: str) -> int:
    """Count number of cameras from camera string"""
    try:
        # Count MP mentions (each camera has MP rating)
        mp_matches = re.findall(r'(\d+(?:\.\d+)?)\s*MP', camera_str, re.IGNORECASE)
        if mp_matches:
            return len(mp_matches)
        
        # Alternative: count "+" separated cameras
        if '+' in camera_str:
            return camera_str.count('+') + 1
            
    except:
        pass
    return 1

def analyze_camera_details(camera_str: str, brand: str, model: str) -> Dict:
    """
    Analyze camera string to determine layout and position.
    Returns dict with layout, x, y positions.
    """
    num_cameras = count_cameras(camera_str)
    
    # Get brand-specific layouts
    brand_layouts = CAMERA_LAYOUTS.get(brand, CAMERA_LAYOUTS.get("Samsung", {}))
    
    # Try to match specific model patterns
    layout_info = None
    for pattern, info in brand_layouts.items():
        if pattern != "default" and pattern.lower() in model.lower():
            layout_info = info
            break
    
    # Fall back to default for brand
    if not layout_info:
        layout_info = brand_layouts.get("default", {"layout": "vertical", "x": 15, "y": 10})
    
    # Adjust based on number of cameras
    layout = layout_info["layout"]
    x = layout_info["x"]
    y = layout_info["y"]
    
    # Large camera modules (4+ cameras) often centered
    if num_cameras >= 4:
        if layout == "vertical":
            y = max(y, 8)  # Extend downward
        elif layout == "square":
            x = min(x, 20)  # Keep in corner but larger
    
    # Periscope/telephoto detection - these modules are usually larger
    if any(keyword in camera_str.lower() for keyword in ['periscope', 'telephoto', '5x', '10x']):
        if layout == "vertical":
            y = max(y, 10)  # Larger vertical module
    
    return {
        "num_cameras": num_cameras,
        "layout": layout,
        "x": x,
        "y": y
    }

def analyze_button_positions(brand: str, model: str, dimensions: Tuple[float, float, float]) -> Dict:
    """
    Analyze button positions based on brand and phone dimensions.
    Returns dict with power_y and volume_y positions (0-100 scale from top).
    """
    height, width, thickness = dimensions
    
    # Get brand-specific button positions
    button_info = BUTTON_POSITIONS.get(brand, BUTTON_POSITIONS.get("Samsung"))
    
    power_y = button_info["power_y"]
    volume_y = button_info["volume_y"]
    
    # Adjust based on phone height - taller phones have buttons slightly higher
    if height > 165:  # Tall phone
        power_y = min(power_y, 45)
        volume_y = min(volume_y, 40)
    elif height < 150:  # Compact phone
        power_y = max(power_y, 48)
        volume_y = max(volume_y, 42)
    
    # Gaming phones (ROG, etc.) often have shoulder buttons
    if 'ROG' in model or 'gaming' in model.lower():
        power_y = 50  # Centered for gaming grip
        volume_y = 45
    
    # Foldable phones have different button positions
    if any(keyword in model.lower() for keyword in ['fold', 'flip', 'razr']):
        power_y = 40
        volume_y = 35
    
    return {
        "power_y": power_y,
        "volume_y": volume_y,
        "power_side": button_info.get("power_side", "right"),
        "volume_side": button_info.get("volume_side", "left")
    }

def convert_gsm_to_phone_specs(gsm_data: Dict, brand: str) -> Optional[Dict]:
    """Convert GSMArena data to our phone format with enhanced parsing"""
    try:
        name = gsm_data.get('name', '')
        
        # Parse dimensions
        dimensions_str = gsm_data.get('dimensions', gsm_data.get('body_dimensions', ''))
        height, width, thickness = parse_dimensions(dimensions_str)
        
        if height == 0 or width == 0:
            # Try alternative keys
            for key in gsm_data:
                if 'dimension' in key.lower():
                    height, width, thickness = parse_dimensions(gsm_data[key])
                    if height > 0:
                        break
        
        if height == 0 or width == 0:
            return None
        
        # Parse weight
        weight_str = gsm_data.get('weight', gsm_data.get('body_weight', ''))
        weight = parse_weight(weight_str)
        if weight == 0:
            for key in gsm_data:
                if 'weight' in key.lower():
                    weight = parse_weight(gsm_data[key])
                    if weight > 0:
                        break
        
        # Parse display
        display_str = gsm_data.get('size', gsm_data.get('display_size', ''))
        screen_size = parse_screen_size(display_str)
        if screen_size == 0:
            for key in gsm_data:
                if 'size' in key.lower() or 'display' in key.lower():
                    screen_size = parse_screen_size(gsm_data[key])
                    if screen_size > 0:
                        break
        
        # Parse year
        announced_str = gsm_data.get('announced', gsm_data.get('launch_announced', ''))
        year = parse_year(announced_str)
        if year == 2024:
            for key in gsm_data:
                if 'announced' in key.lower() or 'launch' in key.lower():
                    year = parse_year(gsm_data[key])
                    if year != 2024:
                        break
        
        # Extract model name (remove brand from name)
        model = name.replace(brand, '').strip()
        
        # Enhanced camera analysis
        camera_str = ""
        for key in ['main camera_single', 'main camera_dual', 'main camera_triple', 'main camera_quad', 'main camera']:
            if key in gsm_data:
                camera_str = gsm_data[key]
                break
        if not camera_str:
            camera_str = gsm_data.get('camera', '')
        
        camera_info = analyze_camera_details(camera_str, brand, model)
        
        # Enhanced button analysis
        button_info = analyze_button_positions(brand, model, (height, width, thickness))
        
        return {
            'brand': brand,
            'model': model,
            'display_name': name,
            'height': height,
            'width': width,
            'thickness': thickness,
            'screen_size': screen_size,
            'weight': weight,
            'num_cameras': camera_info['num_cameras'],
            'camera_layout': camera_info['layout'],
            'camera_x': camera_info['x'],
            'camera_y': camera_info['y'],
            'power_button_y': button_info['power_y'],
            'volume_button_y': button_info['volume_y'],
            'year': year,
            'image_url': gsm_data.get('image_url')
        }
        
    except Exception as e:
        logger.error(f"Error converting GSM data: {e}")
        return None

def fetch_phones_from_gsmarena(query: str) -> List[Dict]:
    """Main function to fetch and convert phone data from GSMArena"""
    results = []
    
    # Search for phones
    search_results = search_phones(query)
    
    for phone in search_results[:5]:  # Limit to 5 to avoid rate limiting
        time.sleep(0.5)  # Be respectful to the server
        
        specs = get_phone_specs(phone['url'])
        if specs:
            # Try to extract brand from name
            brand = specs.get('name', '').split()[0] if specs.get('name') else 'Unknown'
            
            converted = convert_gsm_to_phone_specs(specs, brand)
            if converted:
                results.append(converted)
    
    return results

# Brand-specific search URLs for bulk import
BRAND_URLS = {
    'Apple': f'{BASE_URL}/apple-phones-48.php',
    'Samsung': f'{BASE_URL}/samsung-phones-9.php',
    'Xiaomi': f'{BASE_URL}/xiaomi-phones-80.php',
    'Google': f'{BASE_URL}/google-phones-107.php',
    'OnePlus': f'{BASE_URL}/oneplus-phones-95.php',
    'Huawei': f'{BASE_URL}/huawei-phones-58.php',
    'Oppo': f'{BASE_URL}/oppo-phones-82.php',
    'Vivo': f'{BASE_URL}/vivo-phones-98.php',
    'Realme': f'{BASE_URL}/realme-phones-118.php',
    'Motorola': f'{BASE_URL}/motorola-phones-4.php',
    'Sony': f'{BASE_URL}/sony-phones-7.php',
    'Asus': f'{BASE_URL}/asus-phones-46.php',
    'Nothing': f'{BASE_URL}/nothing-phones-128.php',
    'POCO': f'{BASE_URL}/xiaomi-phones-80.php',  # POCO is under Xiaomi
    'Honor': f'{BASE_URL}/honor-phones-121.php',
    'ZTE': f'{BASE_URL}/zte-phones-62.php',
}

def get_brand_phones(brand: str, limit: int = 10) -> List[Dict]:
    """Get phones from a specific brand"""
    url = BRAND_URLS.get(brand)
    if not url:
        return []
    
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        phones = []
        
        makers = soup.find_all('div', class_='makers')
        for maker in makers:
            links = maker.find_all('a')
            for link in links[:limit * 2]:  # Get more to filter
                phone_url = link.get('href', '')
                img = link.find('img')
                name_span = link.find('span')
                
                if name_span:
                    full_name = name_span.get_text(strip=True)
                    # Filter for POCO if needed
                    if brand == 'POCO' and 'POCO' not in full_name:
                        continue
                    
                    phones.append({
                        'name': full_name,
                        'url': f"{BASE_URL}/{phone_url}" if not phone_url.startswith('http') else phone_url,
                        'image': img.get('src') if img else None,
                        'brand': brand
                    })
                    
                    if len(phones) >= limit:
                        break
            if len(phones) >= limit:
                break
        
        return phones[:limit]
        
    except Exception as e:
        logger.error(f"Error fetching brand phones: {e}")
        return []
