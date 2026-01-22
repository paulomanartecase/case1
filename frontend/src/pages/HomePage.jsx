import { useState, useEffect, useCallback, useRef } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { Search, Smartphone, Ruler, Camera, CircleDot, X, Database } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { toast } from "sonner";
import { API } from "@/App";

export default function HomePage() {
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState("");
  const [phones, setPhones] = useState([]);
  const [brands, setBrands] = useState([]);
  const [selectedBrand, setSelectedBrand] = useState(null);
  const [loading, setLoading] = useState(true);
  const [searchResults, setSearchResults] = useState([]);
  
  // Autocomplete state
  const [suggestions, setSuggestions] = useState([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [activeSuggestion, setActiveSuggestion] = useState(-1);
  const searchRef = useRef(null);

  const fetchPhones = useCallback(async () => {
    try {
      setLoading(true);
      const params = {};
      if (selectedBrand) params.brand = selectedBrand;
      if (searchQuery) params.search = searchQuery;
      
      const response = await axios.get(`${API}/phones`, { params });
      setPhones(response.data);
      setSearchResults(response.data);
    } catch (error) {
      console.error("Error fetching phones:", error);
      toast.error("Erro ao carregar telemóveis");
    } finally {
      setLoading(false);
    }
  }, [selectedBrand, searchQuery]);

  const fetchBrands = async () => {
    try {
      const response = await axios.get(`${API}/brands`);
      setBrands(response.data);
    } catch (error) {
      console.error("Error fetching brands:", error);
    }
  };

  const fetchAutocomplete = async (query) => {
    if (query.length < 2) {
      setSuggestions([]);
      return;
    }
    try {
      const response = await axios.get(`${API}/autocomplete`, { params: { q: query, limit: 8 } });
      setSuggestions(response.data);
      setShowSuggestions(true);
    } catch (error) {
      console.error("Error fetching autocomplete:", error);
    }
  };

  useEffect(() => {
    fetchBrands();
    fetchPhones();
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchPhones();
    }, 300);
    return () => clearTimeout(timer);
  }, [searchQuery, selectedBrand, fetchPhones]);

  // Autocomplete debounce
  useEffect(() => {
    const timer = setTimeout(() => {
      fetchAutocomplete(searchQuery);
    }, 150);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  // Close suggestions on outside click
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (searchRef.current && !searchRef.current.contains(event.target)) {
        setShowSuggestions(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handlePhoneSelect = (phoneId) => {
    navigate(`/results/${phoneId}`);
  };

  const handleSuggestionClick = (suggestion) => {
    setShowSuggestions(false);
    navigate(`/results/${suggestion.id}`);
  };

  const handleKeyDown = (e) => {
    if (!showSuggestions || suggestions.length === 0) return;
    
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveSuggestion(prev => Math.min(prev + 1, suggestions.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveSuggestion(prev => Math.max(prev - 1, -1));
    } else if (e.key === "Enter" && activeSuggestion >= 0) {
      e.preventDefault();
      handleSuggestionClick(suggestions[activeSuggestion]);
    } else if (e.key === "Escape") {
      setShowSuggestions(false);
    }
  };

  const clearSearch = () => {
    setSearchQuery("");
    setSuggestions([]);
    setShowSuggestions(false);
  };

  return (
    <div className="min-h-screen bg-[#0A0A0A] relative overflow-hidden">
      {/* Hero Glow Background */}
      <div className="absolute inset-0 hero-glow pointer-events-none" />
      
      {/* Header */}
      <header className="relative z-10 pt-8 pb-4 px-6 md:px-12">
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Smartphone className="w-8 h-8 text-blue-500" strokeWidth={1.5} />
            <h1 className="text-2xl font-black tracking-tight text-white" style={{ fontFamily: 'Chivo, sans-serif' }}>
              PhoneCompare
            </h1>
          </div>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate("/admin")}
            className="text-gray-400 hover:text-white hover:bg-[#1E1E1E] gap-2"
            data-testid="admin-link"
          >
            <Database className="w-4 h-4" strokeWidth={1.5} />
            <span className="hidden sm:inline">Importar</span>
          </Button>
        </div>
      </header>

      {/* Hero Section */}
      <main className="relative z-10 px-6 md:px-12 pt-12 md:pt-24 pb-12">
        <div className="max-w-4xl mx-auto text-center space-y-8">
          <h2 
            className="text-4xl sm:text-5xl lg:text-6xl font-black tracking-tighter leading-none text-white"
            style={{ fontFamily: 'Chivo, sans-serif' }}
            data-testid="hero-title"
          >
            Encontre capas
            <span className="text-blue-500"> compatíveis</span>
          </h2>
          
          <p className="text-lg md:text-xl text-gray-400 max-w-2xl mx-auto leading-relaxed">
            O cliente quer uma capa para um telemóvel que não tem em stock? 
            Pesquise e descubra capas de outros modelos que são compatíveis.
          </p>

          {/* Search Bar with Autocomplete */}
          <div className="relative max-w-2xl mx-auto mt-8" ref={searchRef}>
            <div className="relative">
              <Search className="absolute left-5 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" strokeWidth={1.5} />
              <Input
                type="text"
                placeholder="Pesquisar telemóvel (ex: iPhone 15, Galaxy S24...)"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyDown={handleKeyDown}
                onFocus={() => suggestions.length > 0 && setShowSuggestions(true)}
                className="w-full h-14 pl-14 pr-12 rounded-full bg-[#1E1E1E] border-[#27272A] text-lg text-white placeholder:text-gray-500 focus:ring-2 focus:ring-blue-500/50 focus:border-blue-500 transition-all search-input"
                data-testid="search-input"
              />
              {searchQuery && (
                <button
                  onClick={clearSearch}
                  className="absolute right-5 top-1/2 -translate-y-1/2 text-gray-500 hover:text-white transition-colors"
                  data-testid="clear-search"
                >
                  <X className="w-5 h-5" strokeWidth={1.5} />
                </button>
              )}
            </div>

            {/* Autocomplete Dropdown */}
            {showSuggestions && suggestions.length > 0 && (
              <div 
                className="absolute top-full left-0 right-0 mt-2 bg-[#121212] border border-[#27272A] rounded-xl overflow-hidden shadow-2xl z-50"
                data-testid="autocomplete-dropdown"
              >
                {suggestions.map((suggestion, index) => (
                  <button
                    key={suggestion.id}
                    onClick={() => handleSuggestionClick(suggestion)}
                    className={`w-full px-5 py-3 flex items-center gap-4 text-left transition-colors ${
                      index === activeSuggestion ? "bg-blue-500/20" : "hover:bg-[#1E1E1E]"
                    }`}
                    data-testid={`suggestion-${index}`}
                  >
                    <div className="w-8 h-8 rounded-lg bg-[#1E1E1E] flex items-center justify-center">
                      <Smartphone className="w-4 h-4 text-gray-500" strokeWidth={1.5} />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-white font-medium truncate">{suggestion.display_name}</p>
                      <p className="text-gray-500 text-sm">{suggestion.brand}</p>
                    </div>
                    <span className="text-xs text-blue-400">Comparar →</span>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Brand Filters */}
          <div className="flex flex-wrap justify-center gap-2 mt-6">
            <Button
              variant={selectedBrand === null ? "default" : "outline"}
              size="sm"
              onClick={() => setSelectedBrand(null)}
              className={`rounded-full px-4 transition-all brand-pill ${
                selectedBrand === null 
                  ? "bg-blue-500 text-white hover:bg-blue-600" 
                  : "bg-[#1E1E1E] border-[#27272A] text-gray-300 hover:bg-[#27272A] hover:text-white"
              }`}
              data-testid="filter-all"
            >
              Todas
            </Button>
            {brands.map((brand) => (
              <Button
                key={brand}
                variant={selectedBrand === brand ? "default" : "outline"}
                size="sm"
                onClick={() => setSelectedBrand(brand)}
                className={`rounded-full px-4 transition-all brand-pill ${
                  selectedBrand === brand 
                    ? "bg-blue-500 text-white hover:bg-blue-600" 
                    : "bg-[#1E1E1E] border-[#27272A] text-gray-300 hover:bg-[#27272A] hover:text-white"
                }`}
                data-testid={`filter-${brand.toLowerCase()}`}
              >
                {brand}
              </Button>
            ))}
          </div>
        </div>

        {/* Phone Grid */}
        <div className="max-w-6xl mx-auto mt-16">
          <h3 
            className="text-xl font-bold text-white mb-6 tracking-tight"
            style={{ fontFamily: 'Chivo, sans-serif' }}
          >
            {searchQuery ? `Resultados para "${searchQuery}"` : "Telemóveis disponíveis"}
            <span className="text-gray-500 font-normal ml-2">({searchResults.length})</span>
          </h3>

          {loading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
              {[...Array(8)].map((_, i) => (
                <div key={i} className="h-48 rounded-xl skeleton" />
              ))}
            </div>
          ) : searchResults.length === 0 ? (
            <div className="text-center py-16">
              <Smartphone className="w-16 h-16 text-gray-600 mx-auto mb-4" strokeWidth={1} />
              <p className="text-gray-500 text-lg">Nenhum telemóvel encontrado</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
              {searchResults.map((phone, index) => (
                <Card
                  key={phone.id}
                  className="bg-[#121212] border-[#27272A] hover:border-blue-500/50 transition-all duration-300 cursor-pointer phone-card card-glow group"
                  onClick={() => handlePhoneSelect(phone.id)}
                  style={{ animationDelay: `${index * 50}ms` }}
                  data-testid={`phone-card-${phone.id}`}
                >
                  <CardContent className="p-5">
                    <div className="flex items-start justify-between mb-3">
                      <div>
                        <Badge 
                          variant="outline" 
                          className="bg-[#1E1E1E] border-[#27272A] text-gray-400 text-xs mb-2"
                        >
                          {phone.brand}
                        </Badge>
                        <h4 className="text-white font-semibold text-base group-hover:text-blue-400 transition-colors">
                          {phone.model}
                        </h4>
                      </div>
                      {phone.image_url ? (
                        <div className="w-12 h-16 rounded-lg overflow-hidden bg-[#1E1E1E]">
                          <img 
                            src={phone.image_url} 
                            alt={phone.display_name}
                            className="w-full h-full object-cover"
                            onError={(e) => {
                              e.target.style.display = 'none';
                              e.target.parentElement.innerHTML = '<div class="w-full h-full flex items-center justify-center"><svg class="w-5 h-5 text-gray-600" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1"><rect x="5" y="2" width="14" height="20" rx="3"/></svg></div>';
                            }}
                          />
                        </div>
                      ) : (
                        <div className="w-10 h-16 phone-placeholder flex items-center justify-center">
                          <Smartphone className="w-5 h-5 text-gray-600" strokeWidth={1} />
                        </div>
                      )}
                    </div>
                    
                    <div className="space-y-2 mt-4">
                      <div className="flex items-center gap-2 text-sm text-gray-400">
                        <Ruler className="w-4 h-4 text-gray-500" strokeWidth={1.5} />
                        <span>{phone.height} × {phone.width} × {phone.thickness} mm</span>
                      </div>
                      <div className="flex items-center gap-2 text-sm text-gray-400">
                        <Camera className="w-4 h-4 text-gray-500" strokeWidth={1.5} />
                        <span>{phone.num_cameras} câmeras • {phone.camera_layout}</span>
                      </div>
                      <div className="flex items-center gap-2 text-sm text-gray-400">
                        <CircleDot className="w-4 h-4 text-gray-500" strokeWidth={1.5} />
                        <span>{phone.screen_size}" • {phone.weight}g</span>
                      </div>
                    </div>

                    <div className="mt-4 pt-3 border-t border-[#27272A]">
                      <span className="text-xs text-blue-400 group-hover:text-blue-300 transition-colors">
                        Encontrar capas compatíveis →
                      </span>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>

        {/* Features Section */}
        <div className="max-w-4xl mx-auto mt-24 grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="text-center p-6">
            <div className="w-12 h-12 rounded-full bg-blue-500/10 flex items-center justify-center mx-auto mb-4">
              <Ruler className="w-6 h-6 text-blue-500" strokeWidth={1.5} />
            </div>
            <h4 className="text-white font-semibold mb-2">Dimensões</h4>
            <p className="text-gray-500 text-sm">
              Tolerância de ±2mm em altura e ±1.5mm em largura
            </p>
          </div>
          <div className="text-center p-6">
            <div className="w-12 h-12 rounded-full bg-purple-500/10 flex items-center justify-center mx-auto mb-4">
              <Camera className="w-6 h-6 text-purple-500" strokeWidth={1.5} />
            </div>
            <h4 className="text-white font-semibold mb-2">Recorte das Câmeras</h4>
            <p className="text-gray-500 text-sm">
              Verifica se o recorte da capa alinha com as câmeras
            </p>
          </div>
          <div className="text-center p-6">
            <div className="w-12 h-12 rounded-full bg-emerald-500/10 flex items-center justify-center mx-auto mb-4">
              <CircleDot className="w-6 h-6 text-emerald-500" strokeWidth={1.5} />
            </div>
            <h4 className="text-white font-semibold mb-2">Recorte dos Botões</h4>
            <p className="text-gray-500 text-sm">
              Confirma que os botões ficam acessíveis
            </p>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="relative z-10 py-8 px-6 border-t border-[#1E1E1E]">
        <div className="max-w-6xl mx-auto text-center">
          <p className="text-gray-600 text-sm">
            PhoneCase Finder © 2024 • Encontre capas compatíveis para qualquer telemóvel
          </p>
        </div>
      </footer>
    </div>
  );
}
