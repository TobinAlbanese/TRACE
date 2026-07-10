/**
 * Shared type definitions for TRACE.
 * Types will be populated during Version 0.1 implementation.
 */

export type ProcessingStatus = "pending" | "processing" | "indexed" | "failed";

export type ExtractionMethod = "manual_upload" | "collector" | "import";

export type ConfidenceLevel = "confirmed" | "probable" | "possible" | "speculative";

export type NoteType = "observation" | "assessment" | "gap" | "hypothesis";
