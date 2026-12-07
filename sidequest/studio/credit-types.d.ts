export interface CreditLayout {
  mode?: "corner-bl" | "corner-br" | "bottom-bar";
  showFieldInfo?: boolean;
  opacity?: number;
  scale?: number;
}

export interface Credit {
  schema: "lightfield.credit.v1";
  target: string;
  context?: string;
  dataCredits: string[];
  processing: string;
  fieldOfView?: string;
  orientation?: string;
  year?: number;
  url?: string;
  layout?: CreditLayout;
}

export type RasterFormat = "image/png" | "image/jpeg" | "image/webp";

export interface CreditState {
  credit: Credit | null;
  showCredit: boolean;
  includeCredit: boolean;
  rasterFormat: RasterFormat;
}
