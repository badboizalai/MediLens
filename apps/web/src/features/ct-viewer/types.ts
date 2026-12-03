// Adapter between the viewer UI and a slice renderer. The Cornerstone3D adapter (next task) implements this;
// BR-042: illustration only, so deliberately no measurement, annotation or window/level API.
export interface SliceStack {
  count: number;
  width: number;
  height: number;
  /** Draw slice `index` (0-based) into `ctx`. */
  draw(index: number, ctx: CanvasRenderingContext2D): void;
}
export type LoadStack = () => Promise<SliceStack>;
