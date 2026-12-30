import type { AiModuleConfig } from "./AiModuleView";

/** Task types and advisory categories match the backend's strict enum patterns. */
export const AI_MODULE_CONFIGS: Record<"FM19" | "FM20" | "FM21" | "FM22", AiModuleConfig> = {
  FM19: {
    code: "FM19",
    title: "AI Crop Identification and Disease Detection",
    description: "M19 model registry and inference records for crop disease detection.",
    taskTypes: ["crop_disease"],
    advisoryCategories: ["disease"],
    defaultTask: "crop_disease",
    defaultCategory: "disease",
    scopeNote: "Covers real crop/disease inference outputs recorded from your deployed vision pipeline.",
  },
  FM20: {
    code: "FM20",
    title: "AI Pest Identification and Risk Detection",
    description: "Record pest identification classes and risk assessments produced by real inference workflows.",
    taskTypes: ["pest_risk"],
    advisoryCategories: ["pest"],
    defaultTask: "pest_risk",
    defaultCategory: "pest",
    scopeNote: "Covers real pest identification and risk inference outputs.",
  },
  FM21: {
    code: "FM21",
    title: "AI Nutrient Deficiency and Fertilizer Recommendation",
    description: "Record nutrient deficiency analyses and fertilizer recommendations alongside real AI advisories.",
    taskTypes: ["nutrient_deficiency"],
    advisoryCategories: ["nutrient"],
    defaultTask: "nutrient_deficiency",
    defaultCategory: "nutrient",
    scopeNote: "Covers real nutrient analysis and fertilizer recommendation results.",
  },
  FM22: {
    code: "FM22",
    title: "AI Pest and Disease Management Advisory",
    description: "Crop protection and pest/disease management guidance persisted as real backend advisories.",
    taskTypes: ["advisory"],
    advisoryCategories: ["general", "disease", "pest", "irrigation"],
    defaultTask: "advisory",
    defaultCategory: "general",
    scopeNote: "Covers real pest and disease management guidance backed by recorded inferences.",
  },
};
