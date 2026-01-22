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
  Check,
  X,
  AlertTriangle,
  ShieldCheck,
  ShieldAlert,
  ShieldX
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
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

// Compatibility badge component
const CompatibilityBadge = ({ level, small = false }) => {
  const badges = {
    excellent: { 
      icon: ShieldCheck, 
      text: "Compatível", 
      class: "bg-emerald-500/20 text-emerald-400 border-emerald-500/30",
      description: "Capa vai servir perfeitamente"
    },
    good: { 
      icon: ShieldCheck, 
      text: "Compatível", 
      class: "bg-green-500/20 text-green-400 border-green-500/30",
      description: "Capa vai servir bem"
    },
    partial: { 
      icon: ShieldAlert, 
      text: "Parcial", 
      class: "bg-amber-500/20 text-amber-400 border-amber-500/30",
      description: "Pode servir com alguns ajustes"
    },
    incompatible: { 
      icon: ShieldX, 
      text: "Incompatível", 
      class: "bg-red-500/20 text-red-400 border-red-500/30",
      description: "Capa não vai servir"
    }
  };

  const badge = badges[level] || badges.incompatible;
  const Icon = badge.icon;

  if (small) {
    return (
      <Badge className={`${badge.class} gap-1`}>
        <Icon className="w-3 h-3" />
        {badge.text}
      </Badge>
    );
  }

  return (
    <div className={`inline-flex flex-col items-center gap-1 px-4 py-2 rounded-lg ${badge.class}`}>
      <div className="flex items-center gap-2">
        <Icon className="w-5 h-5" />
        <span className="font-bold">{badge.text}</span>
      </div>
      <span className="text-xs opacity-80">{badge.description}</span>
    </div>
  );
};

// Compatibility detail row
const CompatibilityRow = ({ label, isOk, value, detail }) => (
  <div className="flex items-center justify-between py-2 border-b border-[#1E1E1E]">
    <span className="text-gray-400 text-sm">{label}</span>
    <div className="flex items-center gap-2">
      <span className="text-white text-sm font-medium">{value}</span>
      {isOk ? (
        <Check className="w-4 h-4 text-emerald-500" />
      ) : (
        <X className="w-4 h-4 text-red-500" />
      )}
    </div>
  </div>
);

// Score progress bar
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
      <div className="h-2 rounded-full bg-[#1E1E1E] overflow-hidden">
        <div 
          className={`h-full rounded-full ${getColor(score)} transition-all duration-500`}
          style={{ width: `${score * 10}%` }}
        />
      </div>
    </div>
  );
};

// Phone comparison modal
const ComparisonModal = ({ isOpen, onClose, referencePhone, comparedPhone, item }) => {
  if (!referencePhone || !comparedPhone || !item) return null;

  const dimDetails = item.dimension_details || {};
  const camDetails = item.camera_details || {};
  const btnDetails = item.button_details || {};

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="bg-[#121212] border-[#27272A] text-white max-w-3xl max-h-[90vh] overflow-y-auto">
        <DialogHeader className="sticky top-0 z-10 bg-[#121212] py-4 -mx-6 px-6 border-b border-[#27272A]">
          <DialogTitle className="text-xl font-bold flex items-center gap-3" style={{ fontFamily: 'Chivo, sans-serif' }}>
            Análise de Compatibilidade
            <CompatibilityBadge level={item.compatibility_level} small />
          </DialogTitle>
        </DialogHeader>
        
        <div className="space-y-6 pt-4">
          {/* Visual Phone Comparison */}
          <div className="bg-[#0A0A0A] rounded-xl p-6">
            <div className="flex justify-center items-end gap-8">
              <div className="text-center">
                <p className="text-xs text-gray-500 mb-2">Telemóvel do Cliente</p>
                <PhoneSilhouette phone={referencePhone} size="lg" showLabels={false} />
                <p className="text-blue-400 text-sm mt-2 font-medium">{referencePhone.display_name}</p>
              </div>
              <div className="text-gray-600 text-xl font-bold pb-16">→</div>
              <div className="text-center">
                <p className="text-xs text-gray-500 mb-2">Capa disponível</p>
                <PhoneSilhouette phone={comparedPhone} size="lg" showLabels={false} />
                <p className="text-purple-400 text-sm mt-2 font-medium">{comparedPhone.display_name}</p>
              </div>
            </div>
          </div>

          {/* Compatibility Summary */}
          <div className="text-center">
            <CompatibilityBadge level={item.compatibility_level} />
          </div>

          {/* Dimension Compatibility */}
          <div className="bg-[#0A0A0A] rounded-xl p-5">
            <h4 className="text-white font-semibold mb-4 flex items-center gap-2">
              <Ruler className="w-4 h-4 text-blue-500" />
              Dimensões
              {dimDetails.dimensions_compatible ? (
                <Check className="w-4 h-4 text-emerald-500 ml-auto" />
              ) : (
                <X className="w-4 h-4 text-red-500 ml-auto" />
              )}
            </h4>
            <div className="space-y-1">
              <CompatibilityRow 
                label="Altura" 
                isOk={dimDetails.height_compatible}
                value={`${dimDetails.height_diff > 0 ? '+' : ''}${dimDetails.height_diff} mm`}
                detail={`${referencePhone.height} → ${comparedPhone.height} mm`}
              />
              <CompatibilityRow 
                label="Largura" 
                isOk={dimDetails.width_compatible}
                value={`${dimDetails.width_diff > 0 ? '+' : ''}${dimDetails.width_diff} mm`}
              />
              <CompatibilityRow 
                label="Espessura" 
                isOk={dimDetails.thickness_compatible}
                value={`${dimDetails.thickness_diff > 0 ? '+' : ''}${dimDetails.thickness_diff} mm`}
              />
            </div>
            <p className="text-xs text-gray-500 mt-3">
              Tolerância: ±2mm altura, ±1.5mm largura, ±1mm espessura
            </p>
          </div>

          {/* Camera Compatibility */}
          <div className="bg-[#0A0A0A] rounded-xl p-5">
            <h4 className="text-white font-semibold mb-4 flex items-center gap-2">
              <Camera className="w-4 h-4 text-purple-500" />
              Recorte das Câmeras
              {camDetails.cutout_compatible ? (
                <Check className="w-4 h-4 text-emerald-500 ml-auto" />
              ) : (
                <X className="w-4 h-4 text-red-500 ml-auto" />
              )}
            </h4>
            <div className="space-y-1">
              <CompatibilityRow 
                label="Posição X" 
                isOk={camDetails.position_compatible}
                value={`Δ ${camDetails.x_diff}%`}
              />
              <CompatibilityRow 
                label="Posição Y" 
                isOk={camDetails.position_compatible}
                value={`Δ ${camDetails.y_diff}%`}
              />
              <CompatibilityRow 
                label="Layout" 
                isOk={camDetails.layout_match}
                value={camDetails.layout_match ? "Igual" : "Diferente"}
              />
              <CompatibilityRow 
                label="Nº Câmeras" 
                isOk={camDetails.camera_count_ok}
                value={`${referencePhone.num_cameras} → ${comparedPhone.num_cameras}`}
              />
            </div>
          </div>

          {/* Button Compatibility */}
          <div className="bg-[#0A0A0A] rounded-xl p-5">
            <h4 className="text-white font-semibold mb-4 flex items-center gap-2">
              <CircleDot className="w-4 h-4 text-amber-500" />
              Recortes dos Botões
              {btnDetails.buttons_compatible ? (
                <Check className="w-4 h-4 text-emerald-500 ml-auto" />
              ) : (
                <X className="w-4 h-4 text-red-500 ml-auto" />
              )}
            </h4>
            <div className="space-y-1">
              <CompatibilityRow 
                label="Botão Power" 
                isOk={btnDetails.power_compatible}
                value={`Δ ${btnDetails.power_diff}%`}
              />
              <CompatibilityRow 
                label="Botões Volume" 
                isOk={btnDetails.volume_compatible}
                value={`Δ ${btnDetails.volume_diff}%`}
              />
            </div>
          </div>

          {/* Scores */}
          <div className="bg-[#0A0A0A] rounded-xl p-5 space-y-4">
            <h4 className="text-white font-semibold">Pontuação</h4>
            <ScoreProgress score={item.dimension_score} label="Dimensões" />
            <ScoreProgress score={item.camera_score} label="Câmeras" />
            <ScoreProgress score={item.button_score} label="Botões" />
            <div className="pt-4 border-t border-[#27272A] flex items-center justify-between">
              <span className="text-gray-300 font-medium">Total</span>
              <span className={`text-xl font-bold ${
                item.score >= 8 ? 'text-emerald-400' : 
                item.score >= 5 ? 'text-amber-400' : 'text-red-400'
              }`}>
                {item.score.toFixed(1)}/10
              </span>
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
  const [compatibleOnly, setCompatibleOnly] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedItem, setSelectedItem] = useState(null);
  const [compatibleCount, setCompatibleCount] = useState(0);
  const [partialCount, setPartialCount] = useState(0);

  const fetchComparison = useCallback(async () => {
    try {
      setLoading(true);
      const params = { limit: 20 };
      if (selectedBrand && selectedBrand !== "all") {
        params.brand = selectedBrand;
      }
      if (compatibleOnly) {
        params.compatible_only = true;
      }
      
      const response = await axios.get(`${API}/compare/${phoneId}`, { params });
      setReferencePhone(response.data.reference_phone);
      setSimilarPhones(response.data.similar_phones);
      setCompatibleCount(response.data.compatible_count || 0);
      setPartialCount(response.data.partial_count || 0);
    } catch (error) {
      console.error("Error fetching comparison:", error);
      toast.error("Erro ao carregar comparação");
      navigate("/");
    } finally {
      setLoading(false);
    }
  }, [phoneId, selectedBrand, compatibleOnly, navigate]);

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

  const openComparison = (item) => {
    setSelectedItem(item);
    setModalOpen(true);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0A0A0A] flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 rounded-full bg-blue-500/20 flex items-center justify-center mx-auto mb-4 animate-pulse">
            <Smartphone className="w-8 h-8 text-blue-500" strokeWidth={1.5} />
          </div>
          <p className="text-gray-400">A procurar capas compatíveis...</p>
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
                Capas Compatíveis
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
                <PhoneSilhouette phone={referencePhone} size="md" />
                <div className="flex-1">
                  <Badge className="bg-blue-500/20 text-blue-400 border-blue-500/30 mb-2">
                    Telemóvel do Cliente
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
                      <p className="text-xs text-gray-500 mb-1">Dimensões</p>
                      <p className="text-white font-medium text-sm">
                        {referencePhone.height} × {referencePhone.width} × {referencePhone.thickness} mm
                      </p>
                    </div>
                    <div className="bg-[#0A0A0A] rounded-lg p-3">
                      <p className="text-xs text-gray-500 mb-1">Câmeras</p>
                      <p className="text-white font-medium text-sm">
                        {referencePhone.num_cameras} • {referencePhone.camera_layout}
                      </p>
                    </div>
                    <div className="bg-[#0A0A0A] rounded-lg p-3">
                      <p className="text-xs text-gray-500 mb-1">Ecrã</p>
                      <p className="text-white font-medium text-sm">{referencePhone.screen_size}"</p>
                    </div>
                    <div className="bg-[#0A0A0A] rounded-lg p-3">
                      <p className="text-xs text-gray-500 mb-1">Peso</p>
                      <p className="text-white font-medium text-sm">{referencePhone.weight}g</p>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Stats */}
        <div className="flex flex-wrap gap-4 mb-6">
          <div className="flex items-center gap-2 px-4 py-2 bg-emerald-500/10 rounded-lg border border-emerald-500/30">
            <ShieldCheck className="w-5 h-5 text-emerald-500" />
            <span className="text-emerald-400 font-medium">{compatibleCount} compatíveis</span>
          </div>
          <div className="flex items-center gap-2 px-4 py-2 bg-amber-500/10 rounded-lg border border-amber-500/30">
            <ShieldAlert className="w-5 h-5 text-amber-500" />
            <span className="text-amber-400 font-medium">{partialCount} parciais</span>
          </div>
        </div>

        {/* Filters */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 mb-6">
          <div className="flex items-center gap-4">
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
            
            <div className="flex items-center gap-2">
              <Switch
                id="compatible-only"
                checked={compatibleOnly}
                onCheckedChange={setCompatibleOnly}
              />
              <Label htmlFor="compatible-only" className="text-gray-400 text-sm cursor-pointer">
                Só compatíveis
              </Label>
            </div>
          </div>
        </div>

        {/* Results Grid */}
        {similarPhones.length === 0 ? (
          <div className="text-center py-16">
            <ShieldX className="w-16 h-16 text-gray-600 mx-auto mb-4" strokeWidth={1} />
            <p className="text-gray-500 text-lg">Nenhuma capa compatível encontrada</p>
            <p className="text-gray-600 text-sm mt-2">Tente remover os filtros</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {similarPhones.map((item, index) => (
              <Card
                key={item.phone.id}
                className={`bg-[#121212] border-[#27272A] transition-all duration-300 cursor-pointer hover:scale-[1.02] ${
                  item.is_compatible ? 'hover:border-emerald-500/50' : 
                  item.compatibility_level === 'partial' ? 'hover:border-amber-500/50' : 
                  'hover:border-red-500/50'
                }`}
                onClick={() => openComparison(item)}
                style={{ animationDelay: `${index * 50}ms` }}
                data-testid={`compatible-phone-${item.phone.id}`}
              >
                <CardContent className="p-5">
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex-1">
                      <CompatibilityBadge level={item.compatibility_level} small />
                      <h4 className="text-white font-semibold text-base mt-2">
                        {item.phone.display_name}
                      </h4>
                      <p className="text-gray-500 text-sm mt-1">
                        {item.phone.height} × {item.phone.width} × {item.phone.thickness} mm
                      </p>
                    </div>
                    <span className={`text-2xl font-bold ${
                      item.score >= 8 ? 'text-emerald-400' : 
                      item.score >= 5 ? 'text-amber-400' : 'text-red-400'
                    }`}>
                      {item.score.toFixed(1)}
                    </span>
                  </div>

                  {/* Quick compatibility checks */}
                  <div className="space-y-2 mb-4">
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-gray-500">Dimensões</span>
                      {item.dimension_details?.dimensions_compatible ? (
                        <Check className="w-4 h-4 text-emerald-500" />
                      ) : (
                        <X className="w-4 h-4 text-red-500" />
                      )}
                    </div>
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-gray-500">Recorte câmeras</span>
                      {item.camera_details?.cutout_compatible ? (
                        <Check className="w-4 h-4 text-emerald-500" />
                      ) : (
                        <X className="w-4 h-4 text-red-500" />
                      )}
                    </div>
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-gray-500">Recorte botões</span>
                      {item.button_details?.buttons_compatible ? (
                        <Check className="w-4 h-4 text-emerald-500" />
                      ) : (
                        <X className="w-4 h-4 text-red-500" />
                      )}
                    </div>
                  </div>

                  <div className="pt-3 border-t border-[#27272A]">
                    <span className="text-xs text-blue-400">
                      Ver análise completa →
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
        comparedPhone={selectedItem?.phone}
        item={selectedItem}
      />
    </div>
  );
}
