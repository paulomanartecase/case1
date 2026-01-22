import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { 
  ArrowLeft, 
  Search, 
  Download, 
  Loader2, 
  CheckCircle, 
  XCircle,
  Smartphone,
  Database,
  Globe
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { toast } from "sonner";
import { API } from "@/App";

export default function AdminPage() {
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [importing, setImporting] = useState({});
  const [brands, setBrands] = useState([]);
  const [selectedBrand, setSelectedBrand] = useState("");
  const [importingBrand, setImportingBrand] = useState(false);
  const [stats, setStats] = useState({ total: 0, brands: 0 });

  useEffect(() => {
    fetchStats();
    fetchAvailableBrands();
  }, []);

  const fetchStats = async () => {
    try {
      const [phonesRes, brandsRes] = await Promise.all([
        axios.get(`${API}/phones`),
        axios.get(`${API}/brands`)
      ]);
      setStats({
        total: phonesRes.data.length,
        brands: brandsRes.data.length
      });
    } catch (error) {
      console.error("Error fetching stats:", error);
    }
  };

  const fetchAvailableBrands = async () => {
    try {
      const response = await axios.get(`${API}/gsmarena/brands`);
      setBrands(response.data.brands);
    } catch (error) {
      console.error("Error fetching brands:", error);
    }
  };

  const handleSearch = async () => {
    if (searchQuery.length < 2) return;
    
    setSearching(true);
    try {
      const response = await axios.get(`${API}/gsmarena/search`, {
        params: { q: searchQuery }
      });
      setSearchResults(response.data);
    } catch (error) {
      console.error("Error searching:", error);
      toast.error("Erro ao pesquisar no GSMArena");
    } finally {
      setSearching(false);
    }
  };

  const handleImportPhone = async (phone) => {
    setImporting(prev => ({ ...prev, [phone.url]: true }));
    
    try {
      const response = await axios.post(`${API}/gsmarena/import`, null, {
        params: { url: phone.url }
      });
      
      if (response.data.success) {
        toast.success(`${phone.name} importado com sucesso!`);
        fetchStats();
        setImporting(prev => ({ ...prev, [phone.url]: 'success' }));
      }
    } catch (error) {
      const message = error.response?.data?.detail || "Erro ao importar";
      toast.error(message);
      setImporting(prev => ({ ...prev, [phone.url]: 'error' }));
    }
  };

  const handleImportBrand = async () => {
    if (!selectedBrand) return;
    
    setImportingBrand(true);
    try {
      const response = await axios.post(`${API}/gsmarena/import-brand`, null, {
        params: { brand: selectedBrand, limit: 10 }
      });
      
      toast.success(response.data.message);
      fetchStats();
    } catch (error) {
      const message = error.response?.data?.detail || "Erro ao importar marca";
      toast.error(message);
    } finally {
      setImportingBrand(false);
    }
  };

  const getImportStatus = (url) => {
    const status = importing[url];
    if (status === true) return 'loading';
    if (status === 'success') return 'success';
    if (status === 'error') return 'error';
    return 'idle';
  };

  return (
    <div className="min-h-screen bg-[#0A0A0A]">
      {/* Header */}
      <header className="sticky top-0 z-20 bg-[#0A0A0A]/95 backdrop-blur-sm border-b border-[#1E1E1E]">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button
              variant="ghost"
              size="icon"
              onClick={() => navigate("/")}
              className="text-gray-400 hover:text-white hover:bg-[#1E1E1E]"
              data-testid="back-button"
            >
              <ArrowLeft className="w-5 h-5" strokeWidth={1.5} />
            </Button>
            <div className="flex items-center gap-3">
              <Database className="w-6 h-6 text-purple-500" strokeWidth={1.5} />
              <span className="text-xl font-bold text-white" style={{ fontFamily: 'Chivo, sans-serif' }}>
                Importar Telemóveis
              </span>
            </div>
          </div>
          
          <div className="flex items-center gap-4 text-sm">
            <div className="flex items-center gap-2 text-gray-400">
              <Smartphone className="w-4 h-4" />
              <span>{stats.total} telemóveis</span>
            </div>
            <div className="flex items-center gap-2 text-gray-400">
              <Globe className="w-4 h-4" />
              <span>{stats.brands} marcas</span>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-8 space-y-8">
        {/* Import by Brand */}
        <Card className="bg-[#121212] border-[#27272A]">
          <CardHeader>
            <CardTitle className="text-white flex items-center gap-2" style={{ fontFamily: 'Chivo, sans-serif' }}>
              <Download className="w-5 h-5 text-purple-500" />
              Importar por Marca
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex gap-4">
              <Select value={selectedBrand} onValueChange={setSelectedBrand}>
                <SelectTrigger className="w-[250px] bg-[#1E1E1E] border-[#27272A] text-white" data-testid="brand-select">
                  <SelectValue placeholder="Selecionar marca" />
                </SelectTrigger>
                <SelectContent className="bg-[#1E1E1E] border-[#27272A]">
                  {brands.map((brand) => (
                    <SelectItem key={brand} value={brand} className="text-white hover:bg-[#27272A]">
                      {brand}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              
              <Button
                onClick={handleImportBrand}
                disabled={!selectedBrand || importingBrand}
                className="bg-purple-600 hover:bg-purple-700 text-white"
                data-testid="import-brand-btn"
              >
                {importingBrand ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Importando...
                  </>
                ) : (
                  <>
                    <Download className="w-4 h-4 mr-2" />
                    Importar 10 Modelos
                  </>
                )}
              </Button>
            </div>
            <p className="text-gray-500 text-sm mt-3">
              Importa os 10 modelos mais recentes da marca selecionada do GSMArena.
            </p>
          </CardContent>
        </Card>

        {/* Search on GSMArena */}
        <Card className="bg-[#121212] border-[#27272A]">
          <CardHeader>
            <CardTitle className="text-white flex items-center gap-2" style={{ fontFamily: 'Chivo, sans-serif' }}>
              <Search className="w-5 h-5 text-blue-500" />
              Pesquisar no GSMArena
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex gap-4">
              <Input
                type="text"
                placeholder="Pesquisar telemóvel (ex: iPhone 16, Galaxy S24...)"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                className="flex-1 bg-[#1E1E1E] border-[#27272A] text-white placeholder:text-gray-500"
                data-testid="gsm-search-input"
              />
              <Button
                onClick={handleSearch}
                disabled={searching || searchQuery.length < 2}
                className="bg-blue-600 hover:bg-blue-700 text-white"
                data-testid="gsm-search-btn"
              >
                {searching ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Search className="w-4 h-4" />
                )}
              </Button>
            </div>

            {/* Search Results */}
            {searchResults.length > 0 && (
              <div className="mt-6 space-y-3">
                <h4 className="text-gray-400 text-sm font-medium">
                  Resultados ({searchResults.length})
                </h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {searchResults.map((phone, index) => {
                    const status = getImportStatus(phone.url);
                    
                    return (
                      <div
                        key={index}
                        className="flex items-center gap-4 p-4 bg-[#0A0A0A] rounded-lg border border-[#27272A]"
                      >
                        {phone.image && (
                          <img
                            src={phone.image}
                            alt={phone.name}
                            className="w-12 h-16 object-contain rounded"
                          />
                        )}
                        <div className="flex-1 min-w-0">
                          <p className="text-white font-medium truncate">{phone.name}</p>
                          <p className="text-gray-500 text-xs truncate">{phone.url}</p>
                        </div>
                        
                        {status === 'idle' && (
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => handleImportPhone(phone)}
                            className="bg-transparent border-blue-500/50 text-blue-400 hover:bg-blue-500/10"
                            data-testid={`import-phone-${index}`}
                          >
                            <Download className="w-4 h-4" />
                          </Button>
                        )}
                        {status === 'loading' && (
                          <Loader2 className="w-5 h-5 text-blue-400 animate-spin" />
                        )}
                        {status === 'success' && (
                          <CheckCircle className="w-5 h-5 text-green-500" />
                        )}
                        {status === 'error' && (
                          <XCircle className="w-5 h-5 text-red-500" />
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Info */}
        <div className="text-center text-gray-500 text-sm">
          <p>Os dados são obtidos do GSMArena.com através de web scraping.</p>
          <p>Respeite os termos de uso e evite importações excessivas.</p>
        </div>
      </main>
    </div>
  );
}
