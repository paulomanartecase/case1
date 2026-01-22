import { useState, useEffect, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import axios from "axios";
import { 
  ArrowLeft, 
  Smartphone, 
  Ruler, 
  Camera, 
  CircleDot,
  Filter,
  Info,
  ChevronDown,
  X
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { toast } from "sonner";
import { API } from "@/App";
import PhoneSilhouette from "@/components/PhoneSilhouette";

// Score badge component
const ScoreBadge = ({ score }) => {
  const getScoreClass = (score) => {
    if (score >= 8) return "score-high";
    if (score >= 5) return "score-medium";
    return "score-low";
  };

  return (
    <span 
      className={`inline-flex items-center justify-center px-3 py-1.5 rounded-full text-sm font-bold score-badge ${getScoreClass(score)}`}
      data-testid="score-badge"
    >
      {score.toFixed(1)}
    </span>
  );
};

// Progress bar with color
const ScoreProgress = ({ score, label }) => {
  const getColor = (score) => {
    if (score >= 8) return "bg-emerald-500";
    if (score >= 5) return "bg-amber-500";
    return "bg-red-500";
  };

  return (
    <div className="space-y-1.5">
      <div className="flex justify-between items-center">
        <span className="text-xs text-gray-500 uppercase tracking-wide">{label}</span>
        <span className="text-xs font-semibold text-gray-300">{score.toFixed(1)}/10</span>
      </div>
      <div className="comparison-bar">
        <div 
          className={`comparison-bar-fill ${getColor(score)}`}
          style={{ width: `${score * 10}%` }}
        />
      </div>
    </div>
  );
};

// Phone comparison modal
const ComparisonModal = ({ isOpen, onClose, referencePhone, comparedPhone, scores }) => {
  if (!referencePhone || !comparedPhone) return null;

  const specs = [
    { label: "Altura", ref: `${referencePhone.height} mm`, comp: `${comparedPhone.height} mm`, diff: Math.abs(referencePhone.height - comparedPhone.height).toFixed(1) },
    { label: "Largura", ref: `${referencePhone.width} mm`, comp: `${comparedPhone.width} mm`, diff: Math.abs(referencePhone.width - comparedPhone.width).toFixed(1) },
    { label: "Espessura", ref: `${referencePhone.thickness} mm`, comp: `${comparedPhone.thickness} mm`, diff: Math.abs(referencePhone.thickness - comparedPhone.thickness).toFixed(1) },
    { label: "Ecrã", ref: `${referencePhone.screen_size}"`, comp: `${comparedPhone.screen_size}"`, diff: Math.abs(referencePhone.screen_size - comparedPhone.screen_size).toFixed(2) },
    { label: "Peso", ref: `${referencePhone.weight}g`, comp: `${comparedPhone.weight}g`, diff: Math.abs(referencePhone.weight - comparedPhone.weight) },
    { label: "Câmeras", ref: referencePhone.num_cameras, comp: comparedPhone.num_cameras, diff: Math.abs(referencePhone.num_cameras - comparedPhone.num_cameras) },
    { label: "Layout Câmeras", ref: referencePhone.camera_layout, comp: comparedPhone.camera_layout, diff: referencePhone.camera_layout === comparedPhone.camera_layout ? "Igual" : "Diferente" },
  ];

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="bg-[#121212] border-[#27272A] text-white max-w-3xl max-h-[85vh] overflow-y-auto">
        <DialogHeader className="sticky-header py-4 -mx-6 px-6 border-b border-[#27272A]">
          <DialogTitle className="text-xl font-bold" style={{ fontFamily: 'Chivo, sans-serif' }}>
            Comparação Detalhada
          </DialogTitle>
        </DialogHeader>
        
        <div className="space-y-6 pt-4">
          {/* Visual Phone Comparison */}
          <div className="bg-[#0A0A0A] rounded-xl p-6">
            <h4 className="text-white font-semibold mb-4 text-center" style={{ fontFamily: 'Chivo, sans-serif' }}>
              Posição das Câmeras e Botões
            </h4>
            <div className="flex justify-center items-end gap-8">
              <div className="text-center">
                <PhoneSilhouette phone={referencePhone} size="lg" showLabels={true} />
                <p className="text-blue-400 text-sm mt-2 font-medium">{referencePhone.brand}</p>
                <p className="text-gray-500 text-xs">{referencePhone.camera_layout}</p>
              </div>
              <div className="text-gray-600 text-2xl font-bold">vs</div>
              <div className="text-center">
                <PhoneSilhouette phone={comparedPhone} size="lg" showLabels={true} />
                <p className="text-purple-400 text-sm mt-2 font-medium">{comparedPhone.brand}</p>
                <p className="text-gray-500 text-xs">{comparedPhone.camera_layout}</p>
              </div>
            </div>
            <div className="flex justify-center gap-6 mt-4 text-xs">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 bg-blue-500 rounded"></div>
                <span className="text-gray-400">Botão Power</span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 bg-purple-500 rounded"></div>
                <span className="text-gray-400">Botões Volume</span>
              </div>
            </div>
          </div>

          {/* Phone names header */}
          <div className="grid grid-cols-3 gap-4 text-center">
            <div className="text-sm text-gray-500">Especificação</div>
            <div>
              <Badge className="bg-blue-500/20 text-blue-400 border-blue-500/30">
                {referencePhone.display_name}
              </Badge>
            </div>
            <div>
              <Badge className="bg-purple-500/20 text-purple-400 border-purple-500/30">
                {comparedPhone.display_name}
              </Badge>
            </div>
          </div>

          {/* Specs comparison */}
          <div className="space-y-3">
            {specs.map((spec, index) => (
              <div key={index} className="grid grid-cols-3 gap-4 py-3 border-b border-[#1E1E1E] items-center">
                <div className="text-sm text-gray-400">{spec.label}</div>
                <div className="text-sm text-white text-center font-medium">{spec.ref}</div>
                <div className="text-sm text-white text-center font-medium">
                  {spec.comp}
                  <span className="text-xs text-gray-500 ml-2">
                    (Δ {spec.diff})
                  </span>
                </div>
              </div>
            ))}
          </div>

          {/* Scores breakdown */}
          <div className="bg-[#0A0A0A] rounded-xl p-5 space-y-4">
            <h4 className="text-white font-semibold mb-4" style={{ fontFamily: 'Chivo, sans-serif' }}>
              Pontuação de Similaridade
            </h4>
            <ScoreProgress score={scores.dimension_score} label="Dimensões" />
            <ScoreProgress score={scores.camera_score} label="Posição Câmeras" />
            <ScoreProgress score={scores.button_score} label="Localização Botões" />
            <div className="pt-4 border-t border-[#27272A] flex items-center justify-between">
              <span className="text-gray-300 font-medium">Pontuação Total</span>
              <ScoreBadge score={scores.score} />
            </div>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default function ResultsPage() {
  const { phoneId } = useParams();
  const navigate = useNavigate();
  
  const [loading, setLoading] = useState(true);
  const [referencePhone, setReferencePhone] = useState(null);
  const [similarPhones, setSimilarPhones] = useState([]);
  const [brands, setBrands] = useState([]);
  const [selectedBrand, setSelectedBrand] = useState("all");
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedComparison, setSelectedComparison] = useState(null);

  const fetchComparison = useCallback(async () => {
    try {
      setLoading(true);
      const params = {};
      if (selectedBrand && selectedBrand !== "all") {
        params.brand = selectedBrand;
      }
      
      const response = await axios.get(`${API}/compare/${phoneId}`, { params });
      setReferencePhone(response.data.reference_phone);
      setSimilarPhones(response.data.similar_phones);
    } catch (error) {
      console.error("Error fetching comparison:", error);
      toast.error("Erro ao carregar comparação");
      navigate("/");
    } finally {
      setLoading(false);
    }
  }, [phoneId, selectedBrand, navigate]);

  const fetchBrands = async () => {
    try {
      const response = await axios.get(`${API}/brands`);
      setBrands(response.data);
    } catch (error) {
      console.error("Error fetching brands:", error);
    }
  };

  useEffect(() => {
    fetchBrands();
    fetchComparison();
  }, [fetchComparison]);

  const openComparison = (phoneData) => {
    setSelectedComparison(phoneData);
    setModalOpen(true);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0A0A0A] flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 rounded-full bg-blue-500/20 flex items-center justify-center mx-auto mb-4 animate-pulse-glow">
            <Smartphone className="w-8 h-8 text-blue-500" strokeWidth={1.5} />
          </div>
          <p className="text-gray-400">A carregar comparação...</p>
        </div>
      </div>
    );
  }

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
              <Smartphone className="w-6 h-6 text-blue-500" strokeWidth={1.5} />
              <span className="text-xl font-bold text-white" style={{ fontFamily: 'Chivo, sans-serif' }}>
                PhoneCompare
              </span>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-8">
        {/* Reference Phone Card */}
        {referencePhone && (
          <Card className="bg-[#121212] border-[#27272A] mb-8" data-testid="reference-phone-card">
            <CardContent className="p-6">
              <div className="flex flex-col md:flex-row gap-6 items-start">
                <div className="w-20 h-32 phone-placeholder flex items-center justify-center shrink-0">
                  <Smartphone className="w-10 h-10 text-gray-600" strokeWidth={1} />
                </div>
                <div className="flex-1">
                  <Badge className="bg-blue-500/20 text-blue-400 border-blue-500/30 mb-2">
                    Telemóvel de Referência
                  </Badge>
                  <h2 
                    className="text-2xl md:text-3xl font-bold text-white mb-4"
                    style={{ fontFamily: 'Chivo, sans-serif' }}
                    data-testid="reference-phone-name"
                  >
                    {referencePhone.display_name}
                  </h2>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div className="bg-[#0A0A0A] rounded-lg p-3">
                      <div className="flex items-center gap-2 text-gray-500 text-xs mb-1">
                        <Ruler className="w-3 h-3" strokeWidth={1.5} />
                        <span>Dimensões</span>
                      </div>
                      <p className="text-white font-medium">
                        {referencePhone.height} × {referencePhone.width} × {referencePhone.thickness} mm
                      </p>
                    </div>
                    <div className="bg-[#0A0A0A] rounded-lg p-3">
                      <div className="flex items-center gap-2 text-gray-500 text-xs mb-1">
                        <Camera className="w-3 h-3" strokeWidth={1.5} />
                        <span>Câmeras</span>
                      </div>
                      <p className="text-white font-medium">
                        {referencePhone.num_cameras} • {referencePhone.camera_layout}
                      </p>
                    </div>
                    <div className="bg-[#0A0A0A] rounded-lg p-3">
                      <div className="flex items-center gap-2 text-gray-500 text-xs mb-1">
                        <CircleDot className="w-3 h-3" strokeWidth={1.5} />
                        <span>Ecrã</span>
                      </div>
                      <p className="text-white font-medium">{referencePhone.screen_size}"</p>
                    </div>
                    <div className="bg-[#0A0A0A] rounded-lg p-3">
                      <div className="flex items-center gap-2 text-gray-500 text-xs mb-1">
                        <Info className="w-3 h-3" strokeWidth={1.5} />
                        <span>Peso</span>
                      </div>
                      <p className="text-white font-medium">{referencePhone.weight}g</p>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Filters and Results Header */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
          <div>
            <h3 
              className="text-xl font-bold text-white"
              style={{ fontFamily: 'Chivo, sans-serif' }}
            >
              Telemóveis Similares
            </h3>
            <p className="text-gray-500 text-sm mt-1">
              Ordenados por pontuação de similaridade (10 = mais parecido)
            </p>
          </div>
          
          <div className="flex items-center gap-3">
            <Filter className="w-4 h-4 text-gray-500" strokeWidth={1.5} />
            <Select value={selectedBrand} onValueChange={setSelectedBrand}>
              <SelectTrigger 
                className="w-[180px] bg-[#1E1E1E] border-[#27272A] text-white"
                data-testid="brand-filter"
              >
                <SelectValue placeholder="Filtrar por marca" />
              </SelectTrigger>
              <SelectContent className="bg-[#1E1E1E] border-[#27272A]">
                <SelectItem value="all" className="text-white hover:bg-[#27272A]">
                  Todas as marcas
                </SelectItem>
                {brands.map((brand) => (
                  <SelectItem 
                    key={brand} 
                    value={brand}
                    className="text-white hover:bg-[#27272A]"
                  >
                    {brand}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>

        {/* Results Grid */}
        {similarPhones.length === 0 ? (
          <div className="text-center py-16">
            <Smartphone className="w-16 h-16 text-gray-600 mx-auto mb-4" strokeWidth={1} />
            <p className="text-gray-500 text-lg">Nenhum telemóvel similar encontrado</p>
            <p className="text-gray-600 text-sm mt-2">Tente remover o filtro de marca</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {similarPhones.map((item, index) => (
              <Card
                key={item.phone.id}
                className="bg-[#121212] border-[#27272A] hover:border-blue-500/50 transition-all duration-300 cursor-pointer phone-card card-glow animate-fade-in"
                onClick={() => openComparison(item)}
                style={{ animationDelay: `${index * 50}ms` }}
                data-testid={`similar-phone-${item.phone.id}`}
              >
                <CardContent className="p-5">
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex-1">
                      <Badge 
                        variant="outline" 
                        className="bg-[#1E1E1E] border-[#27272A] text-gray-400 text-xs mb-2"
                      >
                        {item.phone.brand}
                      </Badge>
                      <h4 className="text-white font-semibold text-base">
                        {item.phone.model}
                      </h4>
                      <p className="text-gray-500 text-sm mt-1">
                        {item.phone.year}
                      </p>
                    </div>
                    <ScoreBadge score={item.score} />
                  </div>

                  {/* Score Breakdown */}
                  <div className="space-y-3 mb-4">
                    <ScoreProgress score={item.dimension_score} label="Dimensões" />
                    <ScoreProgress score={item.camera_score} label="Câmeras" />
                    <ScoreProgress score={item.button_score} label="Botões" />
                  </div>

                  {/* Quick Specs */}
                  <div className="pt-3 border-t border-[#27272A] space-y-2">
                    <div className="flex items-center gap-2 text-xs text-gray-400">
                      <Ruler className="w-3 h-3" strokeWidth={1.5} />
                      <span>{item.phone.height} × {item.phone.width} × {item.phone.thickness} mm</span>
                    </div>
                    <div className="flex items-center gap-2 text-xs text-gray-400">
                      <Camera className="w-3 h-3" strokeWidth={1.5} />
                      <span>{item.phone.num_cameras} câmeras • {item.phone.camera_layout}</span>
                    </div>
                  </div>

                  <div className="mt-4 pt-3 border-t border-[#27272A]">
                    <span className="text-xs text-blue-400">
                      Ver comparação detalhada →
                    </span>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </main>

      {/* Comparison Modal */}
      <ComparisonModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        referencePhone={referencePhone}
        comparedPhone={selectedComparison?.phone}
        scores={selectedComparison || { score: 0, dimension_score: 0, camera_score: 0, button_score: 0 }}
      />
    </div>
  );
}
