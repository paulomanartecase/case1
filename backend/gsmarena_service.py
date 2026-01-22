"""
GSMArena Scraper Service
Fetches phone specifications from GSMArena website
"""
import requests
from bs4 import BeautifulSoup
import re
import time
import logging
from typing import Optional, Dict, List
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Headers to mimic browser request
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
    'Connection': 'keep-alive',
}

BASE_URL = "https://www.gsmarena.com"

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
        
        # Parse specs tables
        spec_tables = soup.find_all('table', {'cellspacing': '0'})
        
        for table in spec_tables:
            rows = table.find_all('tr')
            for row in rows:
                header = row.find('th')
                if not header:
                    header = row.find('td', class_='ttl')
                
                value_td = row.find('td', class_='nfo')
                
                if header and value_td:
                    key = header.get_text(strip=True).lower()
                    value = value_td.get_text(strip=True)
                    specs[key] = value
        
        return specs
        
    except Exception as e:
        logger.error(f"Error fetching phone specs: {e}")
        return None

def parse_dimensions(dimension_str: str) -> tuple:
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
        # Count MP mentions
        mp_count = len(re.findall(r'\d+\s*MP', camera_str, re.IGNORECASE))
        if mp_count > 0:
            return mp_count
    except:
        pass
    return 1

def determine_camera_layout(camera_str: str, brand: str) -> tuple:
    """Determine camera layout and position based on brand and camera count"""
    num_cameras = count_cameras(camera_str)
    
    # Default positions based on common layouts
    layouts = {
        'Apple': ('square', 25, 10),
        'Samsung': ('vertical', 25, 10),
        'Google': ('horizontal', 50, 8),
        'Xiaomi': ('vertical', 25, 12),
        'OnePlus': ('vertical', 25, 12),
        'POCO': ('vertical', 25, 12),
        'Realme': ('vertical', 25, 10),
        'Oppo': ('vertical', 25, 12),
        'Vivo': ('circular', 50, 12),
        'Huawei': ('circular', 50, 15),
        'Motorola': ('circular', 50, 12),
        'Nothing': ('vertical', 50, 15),
        'Sony': ('vertical', 25, 10),
        'Asus': ('vertical', 50, 15),
    }
    
    layout, x, y = layouts.get(brand, ('vertical', 25, 12))
    return layout, x, y

def convert_gsm_to_phone_specs(gsm_data: Dict, brand: str) -> Optional[Dict]:
    """Convert GSMArena data to our phone format"""
    try:
        name = gsm_data.get('name', '')
        
        # Parse dimensions
        dimensions = gsm_data.get('dimensions', gsm_data.get('body', ''))
        height, width, thickness = parse_dimensions(dimensions)
        
        if height == 0 or width == 0:
            return None
        
        # Parse weight
        weight = parse_weight(gsm_data.get('weight', ''))
        
        # Parse display
        display = gsm_data.get('size', gsm_data.get('display', ''))
        screen_size = parse_screen_size(display)
        
        # Parse year
        announced = gsm_data.get('announced', gsm_data.get('launch', ''))
        year = parse_year(announced)
        
        # Parse cameras
        camera_info = gsm_data.get('main camera', gsm_data.get('camera', ''))
        num_cameras = count_cameras(camera_info)
        layout, cam_x, cam_y = determine_camera_layout(camera_info, brand)
        
        # Extract model name (remove brand from name)
        model = name.replace(brand, '').strip()
        
        return {
            'brand': brand,
            'model': model,
            'display_name': name,
            'height': height,
            'width': width,
            'thickness': thickness,
            'screen_size': screen_size,
            'weight': weight,
            'num_cameras': num_cameras,
            'camera_layout': layout,
            'camera_x': cam_x,
            'camera_y': cam_y,
            'power_button_y': 45,  # Standard position
            'volume_button_y': 40,  # Standard position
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
            for link in links[:limit]:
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
        
        return phones[:limit]
        
    except Exception as e:
        logger.error(f"Error fetching brand phones: {e}")
        return []
