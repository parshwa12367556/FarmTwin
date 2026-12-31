"use client";

import type {
  CoordinatePoint, FarmZone, SensorPosition, TwinFarmSummary, TwinState,
} from "../types";
import { FarmMap } from "./FarmMap";

export interface BoundaryMapPickerProps {
  points: CoordinatePoint[];
  onChange: (points: CoordinatePoint[]) => void;
  existingBoundary: CoordinatePoint[];
  zones?: FarmZone[];
  sensorPositions?: SensorPosition[];
  robots?: TwinState["robots"] | null;
  farms?: TwinFarmSummary[];
}

/** Real Geoapify-labeled Leaflet map for drawing and editing WGS84 farm boundaries (M07). */
export function BoundaryMapPicker({
  points, onChange, existingBoundary, zones, sensorPositions, robots, farms,
}: BoundaryMapPickerProps) {
  return (
    <FarmMap
      mode="draw"
      points={points}
      onChange={onChange}
      existingBoundary={existingBoundary}
      zones={zones}
      sensorPositions={sensorPositions}
      robots={robots}
      farms={farms}
    />
  );
}
