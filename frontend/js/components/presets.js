export const PRESETS = [
    { short: "HD 520 · i5-6200U", gpu: "Intel HD Graphics 520", cpu: "Intel Core i5-6200U", ram_gb: 8 },
    { short: "HD 5500 · i5-5200U", gpu: "Intel HD Graphics 5500", cpu: "Intel Core i5-5200U", ram_gb: 8 },
    { short: "HD 520 · i3-6006U", gpu: "Intel HD Graphics 520", cpu: "Intel Core i3-6006U", ram_gb: 4 },
    { short: "MX130 · i5-8250U", gpu: "NVIDIA GeForce MX130", cpu: "Intel Core i5-8250U", ram_gb: 8 },
    { short: "Vega 8 · Ryzen 5 3500U", gpu: "AMD Radeon Vega 8", cpu: "AMD Ryzen 5 3500U", ram_gb: 8 },
    { short: "GTX 1650 · i7-9750H", gpu: "NVIDIA GeForce GTX 1650 Mobile", cpu: "Intel Core i7-9750H", ram_gb: 16 },
];
/** "Intel HD Graphics 520 · Intel Core i5-6200U · 8 GB" */
export const machineText = (m) => `${m.gpu} · ${m.cpu}${m.ram_gb ? ` · ${m.ram_gb} GB` : ""}`;
