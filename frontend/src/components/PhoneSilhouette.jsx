import React from 'react';

/**
 * PhoneSilhouette - Visual representation of phone with camera and button positions
 */
export default function PhoneSilhouette({ 
  phone, 
  size = "md", 
  showLabels = false,
  className = "" 
}) {
  const sizes = {
    sm: { width: 40, height: 80 },
    md: { width: 60, height: 120 },
    lg: { width: 80, height: 160 },
    xl: { width: 100, height: 200 }
  };

  const { width, height } = sizes[size] || sizes.md;
  
  // Camera module dimensions based on layout
  const cameraModules = {
    square: { width: 22, height: 22, rx: 4 },
    vertical: { width: 14, height: 28, rx: 4 },
    horizontal: { width: 90, height: 10, rx: 4 },
    circular: { width: 20, height: 20, rx: 10 }
  };

  const module = cameraModules[phone.camera_layout] || cameraModules.vertical;
  
  // Calculate actual positions
  const camX = (phone.camera_x / 100) * width;
  const camY = (phone.camera_y / 100) * height;
  
  // Button positions (on the side)
  const powerY = (phone.power_button_y / 100) * height;
  const volumeY = (phone.volume_button_y / 100) * height;

  // Camera lenses based on count
  const renderCameraLenses = () => {
    const lenses = [];
    const count = Math.min(phone.num_cameras || 2, 4);
    const lensRadius = module.width > 20 ? 4 : 3;
    
    if (phone.camera_layout === 'horizontal') {
      // Horizontal layout - lenses in a row
      const spacing = module.width / (count + 1);
      for (let i = 0; i < count; i++) {
        lenses.push(
          <circle 
            key={i}
            cx={camX - module.width/2 + spacing * (i + 1)} 
            cy={camY}
            r={lensRadius}
            fill="#1E1E1E"
            stroke="#27272A"
            strokeWidth="1"
          />
        );
      }
    } else if (phone.camera_layout === 'square') {
      // Square layout - 2x2 grid
      const positions = [
        { x: -4, y: -4 }, { x: 4, y: -4 },
        { x: -4, y: 4 }, { x: 4, y: 4 }
      ];
      for (let i = 0; i < Math.min(count, 4); i++) {
        lenses.push(
          <circle 
            key={i}
            cx={camX + positions[i].x} 
            cy={camY + positions[i].y}
            r={lensRadius}
            fill="#1E1E1E"
            stroke="#27272A"
            strokeWidth="1"
          />
        );
      }
    } else if (phone.camera_layout === 'circular') {
      // Circular layout - center and ring
      lenses.push(
        <circle 
          key="center"
          cx={camX} 
          cy={camY}
          r={lensRadius + 1}
          fill="#1E1E1E"
          stroke="#27272A"
          strokeWidth="1"
        />
      );
      if (count > 1) {
        const angle = (2 * Math.PI) / (count - 1);
        for (let i = 0; i < count - 1; i++) {
          const x = camX + Math.cos(angle * i - Math.PI/2) * 6;
          const y = camY + Math.sin(angle * i - Math.PI/2) * 6;
          lenses.push(
            <circle 
              key={i}
              cx={x} 
              cy={y}
              r={lensRadius - 1}
              fill="#1E1E1E"
              stroke="#27272A"
              strokeWidth="1"
            />
          );
        }
      }
    } else {
      // Vertical layout - stacked
      const spacing = module.height / (count + 1);
      for (let i = 0; i < count; i++) {
        lenses.push(
          <circle 
            key={i}
            cx={camX} 
            cy={camY - module.height/2 + spacing * (i + 1)}
            r={lensRadius}
            fill="#1E1E1E"
            stroke="#27272A"
            strokeWidth="1"
          />
        );
      }
    }
    
    return lenses;
  };

  return (
    <div className={`relative inline-block ${className}`}>
      <svg 
        width={width + 20} 
        height={height + 10} 
        viewBox={`-10 -5 ${width + 20} ${height + 10}`}
        className="overflow-visible"
      >
        {/* Phone body */}
        <rect
          x={0}
          y={0}
          width={width}
          height={height}
          rx={8}
          fill="#0A0A0A"
          stroke="#27272A"
          strokeWidth="2"
        />
        
        {/* Screen notch/dynamic island (top center) */}
        <rect
          x={width/2 - 10}
          y={4}
          width={20}
          height={4}
          rx={2}
          fill="#1E1E1E"
        />
        
        {/* Camera module background */}
        {phone.camera_layout === 'horizontal' ? (
          <rect
            x={camX - module.width/2}
            y={camY - module.height/2}
            width={module.width}
            height={module.height}
            rx={module.rx}
            fill="#121212"
            stroke="#27272A"
            strokeWidth="1"
          />
        ) : (
          <rect
            x={camX - module.width/2}
            y={camY - module.height/2}
            width={module.width}
            height={module.height}
            rx={module.rx}
            fill="#121212"
            stroke="#27272A"
            strokeWidth="1"
          />
        )}
        
        {/* Camera lenses */}
        {renderCameraLenses()}
        
        {/* Power button (right side) */}
        <rect
          x={width}
          y={powerY - 8}
          width={3}
          height={16}
          rx={1}
          fill="#3B82F6"
          opacity={0.8}
        />
        
        {/* Volume buttons (left side for most, right for some) */}
        <rect
          x={-3}
          y={volumeY - 12}
          width={3}
          height={24}
          rx={1}
          fill="#8B5CF6"
          opacity={0.8}
        />
        
        {/* Labels */}
        {showLabels && (
          <>
            <text x={width + 6} y={powerY + 4} fill="#3B82F6" fontSize="8" fontFamily="monospace">
              PWR
            </text>
            <text x={-20} y={volumeY + 4} fill="#8B5CF6" fontSize="8" fontFamily="monospace">
              VOL
            </text>
          </>
        )}
      </svg>
    </div>
  );
}
