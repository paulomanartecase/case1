from fastapi import FastAPI, APIRouter, HTTPException, Query, BackgroundTasks
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import math
import asyncio
from concurrent.futures import ThreadPoolExecutor

# Import GSMArena service
from gsmarena_service import search_phones, get_phone_specs, convert_gsm_to_phone_specs, get_brand_phones

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Thread pool for blocking GSMArena requests
executor = ThreadPoolExecutor(max_workers=3)

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Phone Models
class PhoneSpecs(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    brand: str
    model: str
    display_name: str
    # Dimensions in mm
    height: float
    width: float
    thickness: float
    # Camera position (0-100 scale for position on back)
    camera_x: float  # horizontal position from left
    camera_y: float  # vertical position from top
    camera_layout: str  # "vertical", "horizontal", "square", "circular"
    num_cameras: int
    # Button positions (0-100 scale)
    power_button_y: float  # position from top on right side
    volume_button_y: float  # position from top on left side
    # Additional specs
    screen_size: float
    weight: float
    image_url: Optional[str] = None
    year: int

class PhoneCreate(BaseModel):
    brand: str
    model: str
    display_name: str
    height: float
    width: float
    thickness: float
    camera_x: float
    camera_y: float
    camera_layout: str
    num_cameras: int
    power_button_y: float
    volume_button_y: float
    screen_size: float
    weight: float
    image_url: Optional[str] = None
    year: int

class PhoneSimilarity(BaseModel):
    phone: PhoneSpecs
    score: float
    dimension_score: float
    camera_score: float
    button_score: float
    is_compatible: bool = False
    compatibility_level: str = "unknown"
    dimension_details: Optional[dict] = None
    camera_details: Optional[dict] = None
    button_details: Optional[dict] = None

class ComparisonResult(BaseModel):
    reference_phone: PhoneSpecs
    similar_phones: List[PhoneSimilarity]
    compatible_count: int = 0
    partial_count: int = 0

# Case compatibility calculation functions
# Tolerances for case compatibility (in mm)
TOLERANCE_HEIGHT = 2.0  # mm - cases can stretch slightly
TOLERANCE_WIDTH = 1.5   # mm - less tolerance on width
TOLERANCE_THICKNESS = 1.0  # mm - thickness is critical
TOLERANCE_CAMERA_POSITION = 5  # % position tolerance

def calculate_dimension_compatibility(phone1: dict, phone2: dict) -> dict:
    """
    Calculate if a case from phone2 could fit phone1.
    Returns compatibility score and detailed analysis.
    """
    height_diff = phone2['height'] - phone1['height']  # Positive = case is bigger
    width_diff = phone2['width'] - phone1['width']
    thickness_diff = phone2['thickness'] - phone1['thickness']
    
    # Check if within tolerance
    height_ok = -TOLERANCE_HEIGHT <= height_diff <= TOLERANCE_HEIGHT * 1.5
    width_ok = -TOLERANCE_WIDTH <= width_diff <= TOLERANCE_WIDTH * 1.5
    thickness_ok = -TOLERANCE_THICKNESS <= thickness_diff <= TOLERANCE_THICKNESS * 2
    
    # Calculate score (10 = perfect fit)
    height_score = max(0, 10 - abs(height_diff) * 2)
    width_score = max(0, 10 - abs(width_diff) * 3)
    thickness_score = max(0, 10 - abs(thickness_diff) * 4)
    
    # Weighted average - width and thickness are more critical for cases
    total_score = (height_score * 0.25 + width_score * 0.35 + thickness_score * 0.4)
    
    return {
        "score": round(total_score, 1),
        "height_diff": round(height_diff, 2),
        "width_diff": round(width_diff, 2),
        "thickness_diff": round(thickness_diff, 2),
        "height_compatible": height_ok,
        "width_compatible": width_ok,
        "thickness_compatible": thickness_ok,
        "dimensions_compatible": height_ok and width_ok and thickness_ok
    }

def calculate_camera_compatibility(phone1: dict, phone2: dict) -> dict:
    """
    Check if camera cutout would align.
    Critical for case compatibility!
    """
    x_diff = abs(phone1['camera_x'] - phone2['camera_x'])
    y_diff = abs(phone1['camera_y'] - phone2['camera_y'])
    
    # Position must be very close for cutout to work
    position_ok = x_diff <= TOLERANCE_CAMERA_POSITION and y_diff <= TOLERANCE_CAMERA_POSITION
    
    # Layout should ideally match
    layout_match = phone1['camera_layout'] == phone2['camera_layout']
    
    # Similar number of cameras (cutout size)
    camera_diff = abs(phone1['num_cameras'] - phone2['num_cameras'])
    camera_count_ok = camera_diff <= 1  # Allow 1 camera difference
    
    # Score calculation
    position_score = max(0, 10 - (x_diff + y_diff) * 0.5)
    layout_score = 10 if layout_match else 4
    camera_score = max(0, 10 - camera_diff * 2)
    
    total_score = (position_score * 0.5 + layout_score * 0.3 + camera_score * 0.2)
    
    # Camera cutout compatible if position is close AND (layout matches OR case cutout is bigger)
    cutout_compatible = position_ok and (layout_match or phone2['num_cameras'] >= phone1['num_cameras'])
    
    return {
        "score": round(total_score, 1),
        "x_diff": round(x_diff, 1),
        "y_diff": round(y_diff, 1),
        "position_compatible": position_ok,
        "layout_match": layout_match,
        "camera_count_ok": camera_count_ok,
        "cutout_compatible": cutout_compatible
    }

def calculate_button_compatibility(phone1: dict, phone2: dict) -> dict:
    """
    Check if button cutouts would align.
    """
    power_diff = abs(phone1['power_button_y'] - phone2['power_button_y'])
    volume_diff = abs(phone1['volume_button_y'] - phone2['volume_button_y'])
    
    # Buttons need to be within 5% for cutouts to align
    power_ok = power_diff <= 5
    volume_ok = volume_diff <= 5
    
    power_score = max(0, 10 - power_diff * 0.5)
    volume_score = max(0, 10 - volume_diff * 0.5)
    
    total_score = (power_score + volume_score) / 2
    
    return {
        "score": round(total_score, 1),
        "power_diff": round(power_diff, 1),
        "volume_diff": round(volume_diff, 1),
        "power_compatible": power_ok,
        "volume_compatible": volume_ok,
        "buttons_compatible": power_ok and volume_ok
    }

def calculate_case_compatibility(phone1: dict, phone2: dict) -> dict:
    """
    Calculate overall case compatibility.
    phone1 = customer's phone (needs a case)
    phone2 = phone we have a case for
    """
    dim = calculate_dimension_compatibility(phone1, phone2)
    cam = calculate_camera_compatibility(phone1, phone2)
    btn = calculate_button_compatibility(phone1, phone2)
    
    # Overall compatibility
    is_compatible = dim['dimensions_compatible'] and cam['cutout_compatible'] and btn['buttons_compatible']
    
    # Might work with some issues
    might_work = dim['dimensions_compatible'] and cam['position_compatible']
    
    # Total score (cameras are critical for cases!)
    total = (dim['score'] * 0.35 + cam['score'] * 0.45 + btn['score'] * 0.2)
    
    # Compatibility level
    if is_compatible and total >= 8:
        compatibility_level = "excellent"
    elif is_compatible and total >= 6:
        compatibility_level = "good"
    elif might_work:
        compatibility_level = "partial"
    else:
        compatibility_level = "incompatible"
    
    return {
        "total": round(total, 1),
        "dimension_score": dim['score'],
        "camera_score": cam['score'],
        "button_score": btn['score'],
        "is_compatible": is_compatible,
        "might_work": might_work,
        "compatibility_level": compatibility_level,
        "dimension_details": dim,
        "camera_details": cam,
        "button_details": btn
    }

# Legacy function for backward compatibility
def calculate_total_similarity(phone1: dict, phone2: dict) -> dict:
    """Calculate overall similarity score (legacy)"""
    result = calculate_case_compatibility(phone1, phone2)
    return {
        "total": result["total"],
        "dimension": result["dimension_score"],
        "camera": result["camera_score"],
        "button": result["button_score"]
    }
        "camera": cam_score,
        "button": btn_score
    }

# Phone image URLs
PHONE_IMAGES = {
    "default": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400",
    "xiaomi": "https://images.unsplash.com/photo-1761907174062-c8baf8b7edb3?w=400",
    "samsung": "https://images.pexels.com/photos/35147149/pexels-photo-35147149.jpeg?w=400",
    "apple": "https://images.unsplash.com/photo-1695822958645-b2b058159215?w=400",
    "google": "https://images.unsplash.com/photo-1761645446921-27d641efa0b5?w=400",
}

# Sample phone database - Extended with 40+ phones
SAMPLE_PHONES = [
    # Xiaomi
    {
        "brand": "Xiaomi", "model": "Redmi Note 9S", "display_name": "Xiaomi Redmi Note 9S",
        "height": 165.75, "width": 76.68, "thickness": 8.8,
        "camera_x": 50, "camera_y": 15, "camera_layout": "square", "num_cameras": 4,
        "power_button_y": 40, "volume_button_y": 35,
        "screen_size": 6.67, "weight": 209, "year": 2020,
        "image_url": "https://images.unsplash.com/photo-1761907174062-c8baf8b7edb3?w=400"
    },
    {
        "brand": "Xiaomi", "model": "Redmi Note 10 Pro", "display_name": "Xiaomi Redmi Note 10 Pro",
        "height": 164.0, "width": 76.5, "thickness": 8.1,
        "camera_x": 25, "camera_y": 12, "camera_layout": "vertical", "num_cameras": 4,
        "power_button_y": 42, "volume_button_y": 38,
        "screen_size": 6.67, "weight": 193, "year": 2021,
        "image_url": "https://images.unsplash.com/photo-1761907174062-c8baf8b7edb3?w=400"
    },
    {
        "brand": "Xiaomi", "model": "Redmi Note 11", "display_name": "Xiaomi Redmi Note 11",
        "height": 159.87, "width": 73.87, "thickness": 8.09,
        "camera_x": 25, "camera_y": 10, "camera_layout": "vertical", "num_cameras": 4,
        "power_button_y": 42, "volume_button_y": 35,
        "screen_size": 6.43, "weight": 179, "year": 2022,
        "image_url": "https://images.unsplash.com/photo-1761907174062-c8baf8b7edb3?w=400"
    },
    {
        "brand": "Xiaomi", "model": "Redmi Note 12 Pro", "display_name": "Xiaomi Redmi Note 12 Pro",
        "height": 162.9, "width": 76.0, "thickness": 7.9,
        "camera_x": 25, "camera_y": 12, "camera_layout": "vertical", "num_cameras": 3,
        "power_button_y": 42, "volume_button_y": 38,
        "screen_size": 6.67, "weight": 187, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1761907174062-c8baf8b7edb3?w=400"
    },
    {
        "brand": "Xiaomi", "model": "13", "display_name": "Xiaomi 13",
        "height": 152.8, "width": 71.5, "thickness": 7.98,
        "camera_x": 25, "camera_y": 12, "camera_layout": "square", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 38,
        "screen_size": 6.36, "weight": 189, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1761907174062-c8baf8b7edb3?w=400"
    },
    {
        "brand": "Xiaomi", "model": "14", "display_name": "Xiaomi 14",
        "height": 152.8, "width": 71.5, "thickness": 8.2,
        "camera_x": 25, "camera_y": 12, "camera_layout": "square", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 38,
        "screen_size": 6.36, "weight": 193, "year": 2024,
        "image_url": "https://images.unsplash.com/photo-1761907174062-c8baf8b7edb3?w=400"
    },
    {
        "brand": "Xiaomi", "model": "14 Ultra", "display_name": "Xiaomi 14 Ultra",
        "height": 161.4, "width": 75.3, "thickness": 9.2,
        "camera_x": 50, "camera_y": 15, "camera_layout": "circular", "num_cameras": 4,
        "power_button_y": 45, "volume_button_y": 38,
        "screen_size": 6.73, "weight": 229, "year": 2024,
        "image_url": "https://images.unsplash.com/photo-1761907174062-c8baf8b7edb3?w=400"
    },
    # Samsung
    {
        "brand": "Samsung", "model": "Galaxy A52", "display_name": "Samsung Galaxy A52",
        "height": 159.9, "width": 75.1, "thickness": 8.4,
        "camera_x": 25, "camera_y": 10, "camera_layout": "vertical", "num_cameras": 4,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.5, "weight": 189, "year": 2021,
        "image_url": "https://images.pexels.com/photos/35147149/pexels-photo-35147149.jpeg?w=400"
    },
    {
        "brand": "Samsung", "model": "Galaxy A54", "display_name": "Samsung Galaxy A54",
        "height": 158.2, "width": 76.7, "thickness": 8.2,
        "camera_x": 25, "camera_y": 10, "camera_layout": "vertical", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.4, "weight": 202, "year": 2023,
        "image_url": "https://images.pexels.com/photos/35147149/pexels-photo-35147149.jpeg?w=400"
    },
    {
        "brand": "Samsung", "model": "Galaxy S21", "display_name": "Samsung Galaxy S21",
        "height": 151.7, "width": 71.2, "thickness": 7.9,
        "camera_x": 15, "camera_y": 8, "camera_layout": "vertical", "num_cameras": 3,
        "power_button_y": 48, "volume_button_y": 42,
        "screen_size": 6.2, "weight": 169, "year": 2021,
        "image_url": "https://images.pexels.com/photos/35147149/pexels-photo-35147149.jpeg?w=400"
    },
    {
        "brand": "Samsung", "model": "Galaxy S22", "display_name": "Samsung Galaxy S22",
        "height": 146.0, "width": 70.6, "thickness": 7.6,
        "camera_x": 25, "camera_y": 10, "camera_layout": "vertical", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.1, "weight": 167, "year": 2022,
        "image_url": "https://images.pexels.com/photos/35147149/pexels-photo-35147149.jpeg?w=400"
    },
    {
        "brand": "Samsung", "model": "Galaxy S23", "display_name": "Samsung Galaxy S23",
        "height": 146.3, "width": 70.9, "thickness": 7.6,
        "camera_x": 25, "camera_y": 10, "camera_layout": "vertical", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.1, "weight": 168, "year": 2023,
        "image_url": "https://images.pexels.com/photos/35147149/pexels-photo-35147149.jpeg?w=400"
    },
    {
        "brand": "Samsung", "model": "Galaxy S24", "display_name": "Samsung Galaxy S24",
        "height": 147.0, "width": 70.6, "thickness": 7.6,
        "camera_x": 25, "camera_y": 10, "camera_layout": "vertical", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.2, "weight": 167, "year": 2024,
        "image_url": "https://images.pexels.com/photos/35147149/pexels-photo-35147149.jpeg?w=400"
    },
    {
        "brand": "Samsung", "model": "Galaxy S24 Ultra", "display_name": "Samsung Galaxy S24 Ultra",
        "height": 162.3, "width": 79.0, "thickness": 8.6,
        "camera_x": 25, "camera_y": 10, "camera_layout": "vertical", "num_cameras": 4,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.8, "weight": 232, "year": 2024,
        "image_url": "https://images.pexels.com/photos/35147149/pexels-photo-35147149.jpeg?w=400"
    },
    # Apple
    {
        "brand": "Apple", "model": "iPhone 13", "display_name": "Apple iPhone 13",
        "height": 146.7, "width": 71.5, "thickness": 7.65,
        "camera_x": 25, "camera_y": 10, "camera_layout": "square", "num_cameras": 2,
        "power_button_y": 50, "volume_button_y": 45,
        "screen_size": 6.1, "weight": 173, "year": 2021,
        "image_url": "https://images.unsplash.com/photo-1695822958645-b2b058159215?w=400"
    },
    {
        "brand": "Apple", "model": "iPhone 13 Pro Max", "display_name": "Apple iPhone 13 Pro Max",
        "height": 160.8, "width": 78.1, "thickness": 7.65,
        "camera_x": 25, "camera_y": 10, "camera_layout": "square", "num_cameras": 3,
        "power_button_y": 50, "volume_button_y": 45,
        "screen_size": 6.7, "weight": 238, "year": 2021,
        "image_url": "https://images.unsplash.com/photo-1695822958645-b2b058159215?w=400"
    },
    {
        "brand": "Apple", "model": "iPhone 14", "display_name": "Apple iPhone 14",
        "height": 146.7, "width": 71.5, "thickness": 7.8,
        "camera_x": 25, "camera_y": 10, "camera_layout": "square", "num_cameras": 2,
        "power_button_y": 50, "volume_button_y": 45,
        "screen_size": 6.1, "weight": 172, "year": 2022,
        "image_url": "https://images.unsplash.com/photo-1695822958645-b2b058159215?w=400"
    },
    {
        "brand": "Apple", "model": "iPhone 14 Pro Max", "display_name": "Apple iPhone 14 Pro Max",
        "height": 160.7, "width": 77.6, "thickness": 7.85,
        "camera_x": 25, "camera_y": 10, "camera_layout": "square", "num_cameras": 3,
        "power_button_y": 50, "volume_button_y": 45,
        "screen_size": 6.7, "weight": 240, "year": 2022,
        "image_url": "https://images.unsplash.com/photo-1695822958645-b2b058159215?w=400"
    },
    {
        "brand": "Apple", "model": "iPhone 15", "display_name": "Apple iPhone 15",
        "height": 147.6, "width": 71.6, "thickness": 7.8,
        "camera_x": 25, "camera_y": 10, "camera_layout": "square", "num_cameras": 2,
        "power_button_y": 50, "volume_button_y": 45,
        "screen_size": 6.1, "weight": 171, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1695822958645-b2b058159215?w=400"
    },
    {
        "brand": "Apple", "model": "iPhone 15 Pro", "display_name": "Apple iPhone 15 Pro",
        "height": 146.6, "width": 70.6, "thickness": 8.25,
        "camera_x": 25, "camera_y": 10, "camera_layout": "square", "num_cameras": 3,
        "power_button_y": 50, "volume_button_y": 45,
        "screen_size": 6.1, "weight": 187, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1695822958645-b2b058159215?w=400"
    },
    {
        "brand": "Apple", "model": "iPhone 15 Pro Max", "display_name": "Apple iPhone 15 Pro Max",
        "height": 159.9, "width": 76.7, "thickness": 8.25,
        "camera_x": 25, "camera_y": 10, "camera_layout": "square", "num_cameras": 3,
        "power_button_y": 50, "volume_button_y": 45,
        "screen_size": 6.7, "weight": 221, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1695822958645-b2b058159215?w=400"
    },
    # Google
    {
        "brand": "Google", "model": "Pixel 6", "display_name": "Google Pixel 6",
        "height": 158.6, "width": 74.8, "thickness": 8.9,
        "camera_x": 50, "camera_y": 8, "camera_layout": "horizontal", "num_cameras": 2,
        "power_button_y": 45, "volume_button_y": 55,
        "screen_size": 6.4, "weight": 207, "year": 2021,
        "image_url": "https://images.unsplash.com/photo-1761645446921-27d641efa0b5?w=400"
    },
    {
        "brand": "Google", "model": "Pixel 7", "display_name": "Google Pixel 7",
        "height": 155.6, "width": 73.2, "thickness": 8.7,
        "camera_x": 50, "camera_y": 8, "camera_layout": "horizontal", "num_cameras": 2,
        "power_button_y": 45, "volume_button_y": 55,
        "screen_size": 6.3, "weight": 197, "year": 2022,
        "image_url": "https://images.unsplash.com/photo-1761645446921-27d641efa0b5?w=400"
    },
    {
        "brand": "Google", "model": "Pixel 7 Pro", "display_name": "Google Pixel 7 Pro",
        "height": 162.9, "width": 76.6, "thickness": 8.9,
        "camera_x": 50, "camera_y": 8, "camera_layout": "horizontal", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 55,
        "screen_size": 6.7, "weight": 212, "year": 2022,
        "image_url": "https://images.unsplash.com/photo-1761645446921-27d641efa0b5?w=400"
    },
    {
        "brand": "Google", "model": "Pixel 8", "display_name": "Google Pixel 8",
        "height": 150.5, "width": 70.8, "thickness": 8.9,
        "camera_x": 50, "camera_y": 8, "camera_layout": "horizontal", "num_cameras": 2,
        "power_button_y": 45, "volume_button_y": 55,
        "screen_size": 6.2, "weight": 187, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1761645446921-27d641efa0b5?w=400"
    },
    {
        "brand": "Google", "model": "Pixel 8 Pro", "display_name": "Google Pixel 8 Pro",
        "height": 162.6, "width": 76.5, "thickness": 8.8,
        "camera_x": 50, "camera_y": 8, "camera_layout": "horizontal", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 55,
        "screen_size": 6.7, "weight": 213, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1761645446921-27d641efa0b5?w=400"
    },
    # OnePlus
    {
        "brand": "OnePlus", "model": "Nord 2", "display_name": "OnePlus Nord 2",
        "height": 158.9, "width": 73.2, "thickness": 8.25,
        "camera_x": 25, "camera_y": 12, "camera_layout": "vertical", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.43, "weight": 189, "year": 2021,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    {
        "brand": "OnePlus", "model": "Nord 3", "display_name": "OnePlus Nord 3",
        "height": 161.2, "width": 73.3, "thickness": 8.2,
        "camera_x": 25, "camera_y": 12, "camera_layout": "vertical", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.74, "weight": 193, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    {
        "brand": "OnePlus", "model": "11", "display_name": "OnePlus 11",
        "height": 163.1, "width": 74.1, "thickness": 8.53,
        "camera_x": 25, "camera_y": 15, "camera_layout": "circular", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.7, "weight": 205, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    {
        "brand": "OnePlus", "model": "12", "display_name": "OnePlus 12",
        "height": 164.3, "width": 75.8, "thickness": 9.15,
        "camera_x": 25, "camera_y": 15, "camera_layout": "circular", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.82, "weight": 220, "year": 2024,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    # POCO
    {
        "brand": "POCO", "model": "X3 Pro", "display_name": "POCO X3 Pro",
        "height": 165.3, "width": 76.8, "thickness": 9.4,
        "camera_x": 50, "camera_y": 15, "camera_layout": "square", "num_cameras": 4,
        "power_button_y": 40, "volume_button_y": 35,
        "screen_size": 6.67, "weight": 215, "year": 2021,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    {
        "brand": "POCO", "model": "F5", "display_name": "POCO F5",
        "height": 161.1, "width": 75.0, "thickness": 7.9,
        "camera_x": 25, "camera_y": 12, "camera_layout": "vertical", "num_cameras": 3,
        "power_button_y": 42, "volume_button_y": 38,
        "screen_size": 6.67, "weight": 181, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    {
        "brand": "POCO", "model": "X6 Pro", "display_name": "POCO X6 Pro",
        "height": 160.45, "width": 74.34, "thickness": 8.25,
        "camera_x": 25, "camera_y": 12, "camera_layout": "vertical", "num_cameras": 3,
        "power_button_y": 42, "volume_button_y": 38,
        "screen_size": 6.67, "weight": 186, "year": 2024,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    # Realme
    {
        "brand": "Realme", "model": "GT 2 Pro", "display_name": "Realme GT 2 Pro",
        "height": 163.2, "width": 74.7, "thickness": 8.18,
        "camera_x": 25, "camera_y": 10, "camera_layout": "vertical", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.7, "weight": 189, "year": 2022,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    {
        "brand": "Realme", "model": "11 Pro+", "display_name": "Realme 11 Pro+",
        "height": 161.6, "width": 73.9, "thickness": 8.2,
        "camera_x": 50, "camera_y": 15, "camera_layout": "circular", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.7, "weight": 189, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    # Motorola
    {
        "brand": "Motorola", "model": "Edge 40", "display_name": "Motorola Edge 40",
        "height": 158.43, "width": 72.0, "thickness": 7.49,
        "camera_x": 50, "camera_y": 12, "camera_layout": "circular", "num_cameras": 2,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.55, "weight": 167, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    {
        "brand": "Motorola", "model": "Edge 40 Pro", "display_name": "Motorola Edge 40 Pro",
        "height": 161.2, "width": 74.0, "thickness": 8.6,
        "camera_x": 50, "camera_y": 12, "camera_layout": "circular", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.67, "weight": 199, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    # Nothing
    {
        "brand": "Nothing", "model": "Phone 1", "display_name": "Nothing Phone 1",
        "height": 159.2, "width": 75.8, "thickness": 8.3,
        "camera_x": 50, "camera_y": 15, "camera_layout": "vertical", "num_cameras": 2,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.55, "weight": 193, "year": 2022,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    {
        "brand": "Nothing", "model": "Phone 2", "display_name": "Nothing Phone 2",
        "height": 162.1, "width": 76.4, "thickness": 8.6,
        "camera_x": 50, "camera_y": 15, "camera_layout": "vertical", "num_cameras": 2,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.7, "weight": 201, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    # Huawei
    {
        "brand": "Huawei", "model": "P60 Pro", "display_name": "Huawei P60 Pro",
        "height": 161.0, "width": 74.5, "thickness": 8.3,
        "camera_x": 50, "camera_y": 15, "camera_layout": "circular", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.67, "weight": 200, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    {
        "brand": "Huawei", "model": "Mate 60 Pro", "display_name": "Huawei Mate 60 Pro",
        "height": 162.6, "width": 76.1, "thickness": 8.1,
        "camera_x": 50, "camera_y": 12, "camera_layout": "circular", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.82, "weight": 225, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    # Oppo
    {
        "brand": "Oppo", "model": "Find X6 Pro", "display_name": "Oppo Find X6 Pro",
        "height": 164.8, "width": 76.2, "thickness": 9.1,
        "camera_x": 50, "camera_y": 15, "camera_layout": "circular", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.82, "weight": 216, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    {
        "brand": "Oppo", "model": "Reno 10 Pro+", "display_name": "Oppo Reno 10 Pro+",
        "height": 162.0, "width": 74.2, "thickness": 8.3,
        "camera_x": 25, "camera_y": 12, "camera_layout": "vertical", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.74, "weight": 194, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    # Vivo
    {
        "brand": "Vivo", "model": "X100 Pro", "display_name": "Vivo X100 Pro",
        "height": 164.1, "width": 75.3, "thickness": 8.9,
        "camera_x": 50, "camera_y": 12, "camera_layout": "circular", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.78, "weight": 225, "year": 2024,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    # Sony
    {
        "brand": "Sony", "model": "Xperia 1 V", "display_name": "Sony Xperia 1 V",
        "height": 165.0, "width": 71.0, "thickness": 8.3,
        "camera_x": 25, "camera_y": 10, "camera_layout": "vertical", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 35,
        "screen_size": 6.5, "weight": 187, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    # Asus
    {
        "brand": "Asus", "model": "ROG Phone 7", "display_name": "Asus ROG Phone 7",
        "height": 173.0, "width": 77.0, "thickness": 10.3,
        "camera_x": 50, "camera_y": 15, "camera_layout": "vertical", "num_cameras": 3,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 6.78, "weight": 239, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
    {
        "brand": "Asus", "model": "Zenfone 10", "display_name": "Asus Zenfone 10",
        "height": 146.5, "width": 68.1, "thickness": 9.4,
        "camera_x": 25, "camera_y": 12, "camera_layout": "vertical", "num_cameras": 2,
        "power_button_y": 45, "volume_button_y": 40,
        "screen_size": 5.92, "weight": 172, "year": 2023,
        "image_url": "https://images.unsplash.com/photo-1767978139637-fe09cbcd13fc?w=400"
    },
]

# Autocomplete suggestions model
class AutocompleteResult(BaseModel):
    id: str
    display_name: str
    brand: str

# API Routes
@api_router.get("/")
async def root():
    return {"message": "PhoneCompare API v1.0"}

@api_router.get("/phones", response_model=List[PhoneSpecs])
async def get_all_phones(
    brand: Optional[str] = Query(None, description="Filter by brand"),
    search: Optional[str] = Query(None, description="Search by model name"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=100, description="Max records to return")
):
    """Get all phones with optional filters"""
    phones = await db.phones.find({}, {"_id": 0}).skip(skip).limit(limit).to_list(limit)
    
    # If database is empty, populate with sample data
    if not phones:
        for phone in SAMPLE_PHONES:
            phone_doc = {**phone, "id": str(uuid.uuid4())}
            await db.phones.insert_one(phone_doc)
        phones = await db.phones.find({}, {"_id": 0}).to_list(1000)
    
    # Apply filters
    if brand:
        phones = [p for p in phones if p['brand'].lower() == brand.lower()]
    
    if search:
        search_lower = search.lower()
        phones = [p for p in phones if 
                  search_lower in p['display_name'].lower() or 
                  search_lower in p['model'].lower() or
                  search_lower in p['brand'].lower()]
    
    return phones

@api_router.get("/phones/{phone_id}", response_model=PhoneSpecs)
async def get_phone(phone_id: str):
    """Get a specific phone by ID"""
    phone = await db.phones.find_one({"id": phone_id}, {"_id": 0})
    if not phone:
        raise HTTPException(status_code=404, detail="Phone not found")
    return phone

@api_router.get("/brands", response_model=List[str])
async def get_brands():
    """Get all unique phone brands"""
    # Use distinct for better performance
    brands = await db.phones.distinct("brand")
    
    # If database is empty, populate with sample data
    if not brands:
        for phone in SAMPLE_PHONES:
            phone_doc = {**phone, "id": str(uuid.uuid4())}
            await db.phones.insert_one(phone_doc)
        brands = await db.phones.distinct("brand")
    
    return sorted(brands)

@api_router.get("/autocomplete", response_model=List[AutocompleteResult])
async def autocomplete(
    q: str = Query(..., min_length=2, description="Search query"),
    limit: int = Query(8, ge=1, le=15, description="Max suggestions")
):
    """Get autocomplete suggestions for phone search"""
    search_lower = q.lower()
    
    # Search in database
    phones = await db.phones.find({}, {"_id": 0, "id": 1, "display_name": 1, "brand": 1}).to_list(200)
    
    # Filter and score matches
    matches = []
    for phone in phones:
        name_lower = phone['display_name'].lower()
        brand_lower = phone['brand'].lower()
        
        # Prioritize starts-with matches
        if name_lower.startswith(search_lower) or brand_lower.startswith(search_lower):
            matches.append((0, phone))
        elif search_lower in name_lower or search_lower in brand_lower:
            matches.append((1, phone))
    
    # Sort by priority and limit
    matches.sort(key=lambda x: x[0])
    results = [{"id": m[1]['id'], "display_name": m[1]['display_name'], "brand": m[1]['brand']} for m in matches[:limit]]
    
    return results

@api_router.get("/compare/{phone_id}", response_model=ComparisonResult)
async def compare_phone(
    phone_id: str,
    brand: Optional[str] = Query(None, description="Filter by brand"),
    limit: int = Query(10, ge=1, le=50, description="Number of results"),
    compatible_only: bool = Query(False, description="Show only compatible cases")
):
    """
    Find compatible cases for a phone.
    Customer has phone_id, we're looking for cases from other phones that might fit.
    """
    # Get reference phone (customer's phone)
    ref_phone = await db.phones.find_one({"id": phone_id}, {"_id": 0})
    if not ref_phone:
        raise HTTPException(status_code=404, detail="Reference phone not found")
    
    # Get all other phones (phones we have cases for)
    query = {"id": {"$ne": phone_id}}
    if brand:
        query["brand"] = {"$regex": f"^{brand}$", "$options": "i"}
    all_phones = await db.phones.find(query, {"_id": 0}).to_list(100)
    
    # Calculate case compatibility
    similarities = []
    compatible_count = 0
    partial_count = 0
    
    for phone in all_phones:
        compat = calculate_case_compatibility(ref_phone, phone)
        
        # Skip if filtering for compatible only
        if compatible_only and not compat['might_work']:
            continue
        
        # Count compatibility levels
        if compat['is_compatible']:
            compatible_count += 1
        elif compat['might_work']:
            partial_count += 1
        
        similarities.append({
            "phone": phone,
            "score": compat["total"],
            "dimension_score": compat["dimension_score"],
            "camera_score": compat["camera_score"],
            "button_score": compat["button_score"],
            "is_compatible": compat["is_compatible"],
            "compatibility_level": compat["compatibility_level"],
            "dimension_details": compat["dimension_details"],
            "camera_details": compat["camera_details"],
            "button_details": compat["button_details"]
        })
    
    # Sort: compatible first, then by score
    similarities.sort(key=lambda x: (
        0 if x["is_compatible"] else (1 if x["compatibility_level"] == "partial" else 2),
        -x["score"]
    ))
    
    # Limit results
    similarities = similarities[:limit]
    
    return {
        "reference_phone": ref_phone,
        "similar_phones": similarities,
        "compatible_count": compatible_count,
        "partial_count": partial_count
    }

@api_router.post("/phones", response_model=PhoneSpecs)
async def create_phone(phone: PhoneCreate):
    """Add a new phone to the database"""
    phone_dict = phone.model_dump()
    phone_dict["id"] = str(uuid.uuid4())
    
    await db.phones.insert_one(phone_dict)
    return phone_dict

@api_router.delete("/phones/{phone_id}")
async def delete_phone(phone_id: str):
    """Delete a phone from the database"""
    result = await db.phones.delete_one({"id": phone_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Phone not found")
    return {"message": "Phone deleted successfully"}

# GSMArena Integration Models
class GSMSearchResult(BaseModel):
    name: str
    url: str
    image: Optional[str] = None

class GSMImportResult(BaseModel):
    success: bool
    message: str
    phones_added: int
    phones_failed: int

# GSMArena Endpoints
@api_router.get("/gsmarena/search", response_model=List[GSMSearchResult])
async def gsm_search(q: str = Query(..., min_length=2, description="Search query")):
    """Search phones on GSMArena"""
    loop = asyncio.get_event_loop()
    results = await loop.run_in_executor(executor, search_phones, q)
    return results

@api_router.post("/gsmarena/import")
async def gsm_import_phone(url: str = Query(..., description="GSMArena phone URL")):
    """Import a single phone from GSMArena URL"""
    loop = asyncio.get_event_loop()
    
    # Fetch specs from GSMArena
    specs = await loop.run_in_executor(executor, get_phone_specs, url)
    
    if not specs:
        raise HTTPException(status_code=400, detail="Could not fetch phone specifications")
    
    # Extract brand from name
    name = specs.get('name', '')
    brand = name.split()[0] if name else 'Unknown'
    
    # Convert to our format
    converted = convert_gsm_to_phone_specs(specs, brand)
    
    if not converted:
        raise HTTPException(status_code=400, detail="Could not parse phone specifications")
    
    # Check if phone already exists
    existing = await db.phones.find_one({
        "display_name": {"$regex": f"^{converted['display_name']}$", "$options": "i"}
    })
    
    if existing:
        raise HTTPException(status_code=409, detail="Phone already exists in database")
    
    # Add to database
    converted["id"] = str(uuid.uuid4())
    await db.phones.insert_one(converted)
    
    # Return without _id
    converted.pop('_id', None)
    
    return {"success": True, "phone": converted}

@api_router.post("/gsmarena/import-brand", response_model=GSMImportResult)
async def gsm_import_brand(
    brand: str = Query(..., description="Brand name"),
    limit: int = Query(10, ge=1, le=20, description="Max phones to import")
):
    """Import multiple phones from a brand via GSMArena"""
    loop = asyncio.get_event_loop()
    
    # Get brand phones list
    phones = await loop.run_in_executor(executor, get_brand_phones, brand, limit)
    
    if not phones:
        raise HTTPException(status_code=404, detail=f"No phones found for brand: {brand}")
    
    added = 0
    failed = 0
    
    for phone in phones:
        try:
            # Check if already exists
            existing = await db.phones.find_one({
                "display_name": {"$regex": f"^{phone['name']}$", "$options": "i"}
            })
            
            if existing:
                failed += 1
                continue
            
            # Fetch detailed specs
            specs = await loop.run_in_executor(executor, get_phone_specs, phone['url'])
            
            if not specs:
                failed += 1
                continue
            
            # Convert
            converted = convert_gsm_to_phone_specs(specs, brand)
            
            if not converted:
                failed += 1
                continue
            
            # Add to database
            converted["id"] = str(uuid.uuid4())
            await db.phones.insert_one(converted)
            added += 1
            
            # Small delay to be respectful
            await asyncio.sleep(0.3)
            
        except Exception as e:
            logger.error(f"Error importing phone {phone.get('name')}: {e}")
            failed += 1
    
    return {
        "success": True,
        "message": f"Imported {added} phones from {brand}",
        "phones_added": added,
        "phones_failed": failed
    }

@api_router.get("/gsmarena/brands")
async def gsm_available_brands():
    """Get list of brands available for import from GSMArena"""
    return {
        "brands": [
            "Apple", "Samsung", "Xiaomi", "Google", "OnePlus", 
            "Huawei", "Oppo", "Vivo", "Realme", "Motorola", 
            "Sony", "Asus", "Nothing", "POCO", "Honor", "ZTE"
        ]
    }

# Camera layout database based on real phone designs
CAMERA_LAYOUTS_DB = {
    # Apple - square module top-left corner
    "Apple": {
        "default": {"layout": "square", "x": 15, "y": 8},
        "Pro Max": {"layout": "square", "x": 15, "y": 8},
        "Pro": {"layout": "square", "x": 15, "y": 8},
    },
    # Samsung - vertical strip on left
    "Samsung": {
        "default": {"layout": "vertical", "x": 15, "y": 6},
        "Galaxy S2": {"layout": "vertical", "x": 10, "y": 5},
        "Galaxy A": {"layout": "vertical", "x": 15, "y": 8},
        "Ultra": {"layout": "vertical", "x": 15, "y": 6},
    },
    # Google Pixel - horizontal bar across top
    "Google": {
        "default": {"layout": "horizontal", "x": 50, "y": 6},
        "Pixel": {"layout": "horizontal", "x": 50, "y": 6},
    },
    # Xiaomi
    "Xiaomi": {
        "default": {"layout": "vertical", "x": 15, "y": 8},
        "Note 9S": {"layout": "square", "x": 50, "y": 12},
        "Note": {"layout": "vertical", "x": 15, "y": 8},
        "Ultra": {"layout": "circular", "x": 50, "y": 15},
        "13": {"layout": "square", "x": 15, "y": 10},
        "14": {"layout": "square", "x": 15, "y": 10},
    },
    # OnePlus
    "OnePlus": {
        "default": {"layout": "circular", "x": 15, "y": 12},
        "11": {"layout": "circular", "x": 15, "y": 12},
        "12": {"layout": "circular", "x": 15, "y": 12},
        "Nord": {"layout": "vertical", "x": 15, "y": 10},
    },
    # POCO
    "POCO": {
        "default": {"layout": "vertical", "x": 15, "y": 10},
        "X3": {"layout": "square", "x": 50, "y": 12},
        "X6": {"layout": "vertical", "x": 15, "y": 10},
        "F": {"layout": "vertical", "x": 15, "y": 10},
    },
    # Realme
    "Realme": {
        "default": {"layout": "vertical", "x": 15, "y": 10},
        "GT": {"layout": "vertical", "x": 15, "y": 8},
        "Pro": {"layout": "circular", "x": 50, "y": 12},
    },
    # Motorola - circular center
    "Motorola": {
        "default": {"layout": "circular", "x": 50, "y": 10},
        "Edge": {"layout": "circular", "x": 50, "y": 10},
    },
    # Nothing - vertical center
    "Nothing": {
        "default": {"layout": "vertical", "x": 50, "y": 12},
        "Phone": {"layout": "vertical", "x": 50, "y": 12},
    },
    # Huawei - circular center
    "Huawei": {
        "default": {"layout": "circular", "x": 50, "y": 12},
        "P60": {"layout": "circular", "x": 50, "y": 15},
        "Mate": {"layout": "circular", "x": 50, "y": 12},
    },
    # Oppo
    "Oppo": {
        "default": {"layout": "vertical", "x": 15, "y": 10},
        "Find": {"layout": "circular", "x": 50, "y": 12},
        "Reno": {"layout": "vertical", "x": 15, "y": 10},
    },
    # Vivo
    "Vivo": {
        "default": {"layout": "circular", "x": 50, "y": 12},
        "X": {"layout": "circular", "x": 50, "y": 12},
    },
    # Sony - vertical left
    "Sony": {
        "default": {"layout": "vertical", "x": 15, "y": 8},
        "Xperia": {"layout": "vertical", "x": 15, "y": 8},
    },
    # Asus
    "Asus": {
        "default": {"layout": "vertical", "x": 50, "y": 12},
        "ROG": {"layout": "vertical", "x": 50, "y": 12},
        "Zenfone": {"layout": "vertical", "x": 15, "y": 10},
    },
}

BUTTON_POSITIONS_DB = {
    "Apple": {"power_y": 50, "volume_y": 40},
    "Samsung": {"power_y": 45, "volume_y": 40},
    "Google": {"power_y": 45, "volume_y": 55},
    "Xiaomi": {"power_y": 42, "volume_y": 35},
    "OnePlus": {"power_y": 45, "volume_y": 40},
    "POCO": {"power_y": 42, "volume_y": 35},
    "Realme": {"power_y": 45, "volume_y": 40},
    "Motorola": {"power_y": 45, "volume_y": 40},
    "Nothing": {"power_y": 45, "volume_y": 40},
    "Huawei": {"power_y": 45, "volume_y": 40},
    "Oppo": {"power_y": 45, "volume_y": 40},
    "Vivo": {"power_y": 45, "volume_y": 40},
    "Sony": {"power_y": 45, "volume_y": 35},
    "Asus": {"power_y": 45, "volume_y": 40},
    "Honor": {"power_y": 45, "volume_y": 40},
    "ZTE": {"power_y": 45, "volume_y": 40},
}

def get_camera_info_for_phone(brand: str, model: str) -> dict:
    """Get camera layout and position based on brand and model"""
    brand_layouts = CAMERA_LAYOUTS_DB.get(brand, CAMERA_LAYOUTS_DB.get("Samsung", {}))
    
    # Try to match specific model patterns
    for pattern, info in brand_layouts.items():
        if pattern != "default" and pattern.lower() in model.lower():
            return info
    
    return brand_layouts.get("default", {"layout": "vertical", "x": 15, "y": 10})

def get_button_info_for_phone(brand: str) -> dict:
    """Get button positions based on brand"""
    return BUTTON_POSITIONS_DB.get(brand, {"power_y": 45, "volume_y": 40})

@api_router.post("/phones/update-positions")
async def update_phone_positions():
    """Update camera and button positions for all phones based on brand/model patterns"""
    phones = await db.phones.find({}, {"_id": 0}).to_list(1000)
    
    updated = 0
    for phone in phones:
        brand = phone.get('brand', '')
        model = phone.get('model', '')
        
        # Get improved positions
        camera_info = get_camera_info_for_phone(brand, model)
        button_info = get_button_info_for_phone(brand)
        
        # Update in database
        result = await db.phones.update_one(
            {"id": phone['id']},
            {"$set": {
                "camera_layout": camera_info['layout'],
                "camera_x": camera_info['x'],
                "camera_y": camera_info['y'],
                "power_button_y": button_info['power_y'],
                "volume_button_y": button_info['volume_y']
            }}
        )
        
        if result.modified_count > 0:
            updated += 1
    
    return {
        "success": True,
        "message": f"Updated {updated} phones with improved positions",
        "total_phones": len(phones),
        "updated": updated
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
