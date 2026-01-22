import requests
import sys
import json
from datetime import datetime

class PhoneCompareAPITester:
    def __init__(self, base_url="https://phonesize.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details
        })

    def test_api_root(self):
        """Test API root endpoint"""
        try:
            response = requests.get(f"{self.base_url}/", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            if success:
                data = response.json()
                details += f", Message: {data.get('message', 'No message')}"
            self.log_test("API Root", success, details)
            return success
        except Exception as e:
            self.log_test("API Root", False, str(e))
            return False

    def test_get_phones(self):
        """Test get all phones endpoint"""
        try:
            response = requests.get(f"{self.base_url}/phones", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            
            if success:
                phones = response.json()
                details += f", Count: {len(phones)} phones"
                # Validate phone structure
                if phones and len(phones) > 0:
                    phone = phones[0]
                    required_fields = ['id', 'brand', 'model', 'display_name', 'height', 'width', 'thickness']
                    missing_fields = [field for field in required_fields if field not in phone]
                    if missing_fields:
                        success = False
                        details += f", Missing fields: {missing_fields}"
                    else:
                        details += ", Structure valid"
                else:
                    success = False
                    details += ", No phones returned"
            
            self.log_test("Get All Phones", success, details)
            return success, response.json() if success else []
        except Exception as e:
            self.log_test("Get All Phones", False, str(e))
            return False, []

    def test_get_phones_with_filters(self):
        """Test phones endpoint with filters"""
        try:
            # Test brand filter
            response = requests.get(f"{self.base_url}/phones?brand=Xiaomi", timeout=10)
            success = response.status_code == 200
            details = f"Brand filter - Status: {response.status_code}"
            
            if success:
                phones = response.json()
                details += f", Xiaomi phones: {len(phones)}"
                # Verify all phones are Xiaomi
                if phones:
                    non_xiaomi = [p for p in phones if p.get('brand', '').lower() != 'xiaomi']
                    if non_xiaomi:
                        success = False
                        details += f", Found non-Xiaomi phones: {len(non_xiaomi)}"
            
            self.log_test("Get Phones - Brand Filter", success, details)
            
            # Test search filter
            response = requests.get(f"{self.base_url}/phones?search=iPhone", timeout=10)
            success2 = response.status_code == 200
            details2 = f"Search filter - Status: {response.status_code}"
            
            if success2:
                phones = response.json()
                details2 += f", iPhone results: {len(phones)}"
            
            self.log_test("Get Phones - Search Filter", success2, details2)
            return success and success2
        except Exception as e:
            self.log_test("Get Phones - Filters", False, str(e))
            return False

    def test_get_brands(self):
        """Test get brands endpoint"""
        try:
            response = requests.get(f"{self.base_url}/brands", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            
            if success:
                brands = response.json()
                details += f", Brands count: {len(brands)}"
                expected_brands = ['Apple', 'Samsung', 'Xiaomi', 'Google', 'OnePlus', 'POCO', 'Realme', 'Motorola', 'Nothing', 'Huawei']
                found_brands = [b for b in expected_brands if b in brands]
                details += f", Expected brands found: {len(found_brands)}/{len(expected_brands)}"
            
            self.log_test("Get Brands", success, details)
            return success, response.json() if success else []
        except Exception as e:
            self.log_test("Get Brands", False, str(e))
            return False, []

    def test_get_specific_phone(self, phone_id):
        """Test get specific phone by ID"""
        try:
            response = requests.get(f"{self.base_url}/phones/{phone_id}", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            
            if success:
                phone = response.json()
                details += f", Phone: {phone.get('display_name', 'Unknown')}"
            elif response.status_code == 404:
                details += ", Phone not found (expected for invalid ID)"
            
            self.log_test("Get Specific Phone", success, details)
            return success, response.json() if success else None
        except Exception as e:
            self.log_test("Get Specific Phone", False, str(e))
            return False, None

    def test_compare_phone(self, phone_id):
        """Test phone comparison endpoint"""
        try:
            response = requests.get(f"{self.base_url}/compare/{phone_id}", timeout=15)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            
            if success:
                comparison = response.json()
                ref_phone = comparison.get('reference_phone')
                similar_phones = comparison.get('similar_phones', [])
                details += f", Reference: {ref_phone.get('display_name', 'Unknown') if ref_phone else 'None'}"
                details += f", Similar phones: {len(similar_phones)}"
                
                # Validate similarity scores
                if similar_phones:
                    scores_valid = all(
                        0 <= item.get('score', -1) <= 10 and
                        0 <= item.get('dimension_score', -1) <= 10 and
                        0 <= item.get('camera_score', -1) <= 10 and
                        0 <= item.get('button_score', -1) <= 10
                        for item in similar_phones
                    )
                    details += f", Scores valid: {scores_valid}"
                    if not scores_valid:
                        success = False
            
            self.log_test("Compare Phone", success, details)
            return success, response.json() if success else None
        except Exception as e:
            self.log_test("Compare Phone", False, str(e))
            return False, None

    def test_compare_with_brand_filter(self, phone_id):
        """Test phone comparison with brand filter"""
        try:
            response = requests.get(f"{self.base_url}/compare/{phone_id}?brand=Samsung", timeout=15)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            
            if success:
                comparison = response.json()
                similar_phones = comparison.get('similar_phones', [])
                details += f", Samsung similar phones: {len(similar_phones)}"
                
                # Verify all results are Samsung
                if similar_phones:
                    non_samsung = [p for p in similar_phones if p.get('phone', {}).get('brand', '').lower() != 'samsung']
                    if non_samsung:
                        success = False
                        details += f", Found non-Samsung phones: {len(non_samsung)}"
            
            self.log_test("Compare Phone - Brand Filter", success, details)
            return success
        except Exception as e:
            self.log_test("Compare Phone - Brand Filter", False, str(e))
            return False

    def run_all_tests(self):
        """Run comprehensive API tests"""
        print("🔍 Starting PhoneCompare API Tests...")
        print(f"📡 Testing API at: {self.base_url}")
        print("=" * 60)
        
        # Test 1: API Root
        if not self.test_api_root():
            print("❌ API Root failed - stopping tests")
            return False
        
        # Test 2: Get all phones
        phones_success, phones = self.test_get_phones()
        if not phones_success or not phones:
            print("❌ Get phones failed - stopping tests")
            return False
        
        # Test 3: Get phones with filters
        self.test_get_phones_with_filters()
        
        # Test 4: Get brands
        brands_success, brands = self.test_get_brands()
        
        # Test 5: Get specific phone (use first phone from list)
        if phones:
            first_phone_id = phones[0]['id']
            phone_success, phone_data = self.test_get_specific_phone(first_phone_id)
            
            # Test 6: Compare phone
            if phone_success:
                self.test_compare_phone(first_phone_id)
                self.test_compare_with_brand_filter(first_phone_id)
        
        # Test 7: Test invalid phone ID
        self.test_get_specific_phone("invalid-id-123")
        
        print("=" * 60)
        print(f"📊 Tests completed: {self.tests_passed}/{self.tests_run} passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return True
        else:
            print("⚠️  Some tests failed")
            return False

def main():
    tester = PhoneCompareAPITester()
    success = tester.run_all_tests()
    
    # Save detailed results
    results = {
        "timestamp": datetime.now().isoformat(),
        "total_tests": tester.tests_run,
        "passed_tests": tester.tests_passed,
        "success_rate": f"{(tester.tests_passed/tester.tests_run*100):.1f}%" if tester.tests_run > 0 else "0%",
        "test_details": tester.test_results
    }
    
    with open("/app/backend_test_results.json", "w") as f:
        json.dump(results, f, indent=2)
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())