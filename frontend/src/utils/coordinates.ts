export interface NormalizedRect {
  norm_x: number;
  norm_y: number;
  norm_width: number;
  norm_height: number;
}

/**
 * Converts a rectangle drawn in on-screen pixel coordinates (relative to the
 * top-left of the currently-rendered page canvas, at whatever zoom level is
 * active) into normalized [0,1] coordinates. This is what makes a signature
 * placement independent of zoom - see backend/app/utils/coordinates.py for
 * the corresponding server-side conversion back into absolute PDF points.
 */
export function pixelRectToNormalized(
  pixelRect: { x: number; y: number; width: number; height: number },
  renderedWidth: number,
  renderedHeight: number
): NormalizedRect {
  const clamp = (v: number) => Math.min(1, Math.max(0, v));
  return {
    norm_x: clamp(pixelRect.x / renderedWidth),
    norm_y: clamp(pixelRect.y / renderedHeight),
    norm_width: clamp(pixelRect.width / renderedWidth),
    norm_height: clamp(pixelRect.height / renderedHeight),
  };
}

export function normalizedRectToPixel(
  rect: NormalizedRect,
  renderedWidth: number,
  renderedHeight: number
) {
  return {
    x: rect.norm_x * renderedWidth,
    y: rect.norm_y * renderedHeight,
    width: rect.norm_width * renderedWidth,
    height: rect.norm_height * renderedHeight,
  };
}
