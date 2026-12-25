// Common cheap laptops to start from. The pairs are typical; the RAM is a usual size and can be changed.
export interface Machine {
  gpu: string;
  cpu: string;
  ram_gb?: number;
}

export const PRESETS: (Machine & { short: string })[] = [
  { short: "HD 520 · i5-6200U", gpu: "Intel HD Graphics 520", cpu: "Intel Core i5-6200U", ram_gb: 8 },
  { short: "UHD 620 · i5-8250U", gpu: "Intel UHD Graphics 620", cpu: "Intel Core i5-8250U", ram_gb: 8 },
  { short: "HD 520 · i3-6006U", gpu: "Intel HD Graphics 520", cpu: "Intel Core i3-6006U", ram_gb: 4 },
  { short: "MX130 · i5-8250U", gpu: "NVIDIA GeForce MX130", cpu: "Intel Core i5-8250U", ram_gb: 8 },
  { short: "Vega 8 · Ryzen 5 3500U", gpu: "AMD Radeon Vega 8", cpu: "AMD Ryzen 5 3500U", ram_gb: 8 },
  { short: "GTX 1650 · i7-9750H", gpu: "NVIDIA GeForce GTX 1650 Mobile", cpu: "Intel Core i7-9750H", ram_gb: 16 },
];

/** "Intel HD Graphics 520 · Intel Core i5-6200U · 8 GB" */
export const machineText = (m: Machine): string => `${m.gpu} · ${m.cpu}${m.ram_gb ? ` · ${m.ram_gb} GB` : ""}`;
