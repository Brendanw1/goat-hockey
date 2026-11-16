/**
 * Regulation NHL rink in SVG, drawn in true rink coordinates (feet).
 *
 * Geometry per NHL rulebook / USA Hockey Rule 103 (verified 2026-11-16):
 * 200 × 85 ft, corner radius 28; goal lines 11 ft from end boards (±89);
 * blue lines 75 ft from end boards (±25); center circle r=15; end circles
 * r=15 centered 20 ft from the goal line (x=±69) and 22 ft off center
 * (y=±22); neutral dots x=±5, y=±22; crease 8 ft wide, 4 ft sides + 6 ft
 * arc from the goal-mouth center; trapezoid 28 ft at the goal line →
 * 22 ft at the end boards; goal 6 ft wide.
 *
 * All shots normalized to attack the +x (right) net upstream in
 * pipeline/build_shots.py. The `tilt` mode is the broadcast-style trick
 * view: CSS 3D rotateX over the same SVG — texture only, geometry intact.
 */
export const RINK_W = 200;
export const RINK_H = 85;
export const NET_X = 89;

const ICE = "#f2f7fb";
const RED = "#c8102e";
const BLUE = "#0033a0";

export function Rink({
  tilt = false,
  children,
  className,
}: {
  tilt?: boolean;
  children?: React.ReactNode;
  className?: string;
}) {
  const svg = (
    <svg viewBox="-104 -46.5 208 93" className={className} role="img" aria-label="NHL rink">
      {/* ice sheet */}
      <rect x={-100} y={-42.5} width={200} height={85} rx={28} fill={ICE} />
      {/* lines */}
      <line x1={-89} x2={-89} y1={-42.5} y2={42.5} stroke={RED} strokeWidth={0.35} />
      <line x1={89} x2={89} y1={-42.5} y2={42.5} stroke={RED} strokeWidth={0.35} />
      <line x1={-25} x2={-25} y1={-42.5} y2={42.5} stroke={BLUE} strokeWidth={1} />
      <line x1={25} x2={25} y1={-42.5} y2={42.5} stroke={BLUE} strokeWidth={1} />
      <line x1={0} x2={0} y1={-42.5} y2={42.5} stroke={RED} strokeWidth={1} />
      {/* center circle */}
      <circle cx={0} cy={0} r={15} fill="none" stroke={BLUE} strokeWidth={0.35} />
      <circle cx={0} cy={0} r={1} fill={BLUE} />
      {/* end circles + dots + hash marks */}
      {[-1, 1].map((sx) =>
        [-1, 1].map((sy) => {
          const cx = sx * 69, cy = sy * 22;
          return (
            <g key={`${sx}${sy}`}>
              <circle cx={cx} cy={cy} r={15} fill="none" stroke={RED} strokeWidth={0.35} />
              <circle cx={cx} cy={cy} r={1} fill={RED} />
              <line x1={cx} x2={cx} y1={cy - 17} y2={cy - 15} stroke={RED} strokeWidth={0.4} />
              <line x1={cx} x2={cx} y1={cy + 15} y2={cy + 17} stroke={RED} strokeWidth={0.4} />
            </g>
          );
        }),
      )}
      {/* neutral dots */}
      {[-1, 1].map((sx) =>
        [-1, 1].map((sy) => (
          <circle key={`n${sx}${sy}`} cx={sx * 5} cy={sy * 22} r={1} fill={RED} />
        )),
      )}
      {/* creases + nets + trapezoids (both ends; shots attack +x) */}
      {[-1, 1].map((sx) => (
        <g key={`e${sx}`}>
          {/* crease: 4 ft sides + 6 ft arc from goal-mouth center */}
          <path
            d={`M ${sx * 89},${-4} L ${sx * 85},${-4} A 6 6 0 0 ${sx === 1 ? 0 : 1} ${sx * 85},4 L ${sx * 89},4`}
            fill="#9ecdf0"
            fillOpacity={0.55}
            stroke={RED}
            strokeWidth={0.3}
          />
          {/* net: 6 ft wide, ~4 ft deep behind the goal line */}
          <rect
            x={sx === 1 ? 89 : -93}
            y={-3}
            width={4}
            height={6}
            fill="none"
            stroke="#e63946"
            strokeWidth={0.45}
          />
          {/* trapezoid */}
          <path
            d={`M ${sx * 89},${-14} L ${sx * 99},${-11} L ${sx * 99},11 L ${sx * 89},14`}
            fill="none"
            stroke={RED}
            strokeWidth={0.3}
          />
        </g>
      ))}
      {/* boards outline on top */}
      <rect x={-100} y={-42.5} width={200} height={85} rx={28} fill="none" stroke="#33415c" strokeWidth={0.8} />
      {children}
    </svg>
  );

  if (!tilt) return svg;
  // rotateX doesn't change layout height, so the wrapper claims a
  // compressed aspect ratio (~cos 48° of the rink's own 208:93) and the
  // transformed svg overflows it visually — overflow stays visible for
  // the drop shadow, the box hugs the visual instead of leaving a void.
  return (
    <div
      style={{
        perspective: "1600px",
        width: "100%",
        aspectRatio: "208 / 112",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        overflow: "visible",
      }}
    >
      <div
        style={{
          width: "100%",
          transform: "rotateX(48deg) rotateZ(-5deg)",
          transformStyle: "preserve-3d",
          filter: "drop-shadow(0 26px 22px rgba(2,8,20,0.55))",
        }}
      >
        {svg}
      </div>
    </div>
  );
}
