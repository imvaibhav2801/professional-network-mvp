/**
 * Hero illustration: people from four fields drawn as clusters. Most links stay
 * inside a field; the amber link is the one Crosslore found across fields.
 */
const FIELDS = [
  { name: "Health and science", color: "#3be0f0" },
  { name: "Technology and data", color: "#9d8cff" },
  { name: "Design and arts", color: "#6f8bff" },
  { name: "Policy and business", color: "#c9cdf5" },
];

// [x, y, radius, field]
const NODES: [number, number, number, number][] = [
  [90, 150, 7, 0], [150, 230, 7, 0], [70, 290, 6, 0], [170, 110, 4, 0],
  [360, 90, 7, 1], [440, 150, 5, 1], [300, 170, 7, 1], [480, 70, 4, 1],
  [110, 400, 6, 2], [210, 360, 5, 2], [260, 450, 7, 2], [60, 450, 4, 2],
  [450, 310, 6, 3], [380, 380, 5, 3], [500, 420, 5, 3], [330, 290, 4, 3],
];

const WITHIN: [number, number][] = [
  [0, 1], [1, 2], [0, 3], [4, 5], [4, 6], [4, 7], [8, 9], [9, 10], [8, 11], [12, 13], [13, 14], [12, 15],
];
const ACROSS: [number, number][] = [[3, 4], [5, 15], [9, 1], [10, 13], [6, 15], [2, 8]];
const MATCH: [number, number] = [1, 6];

export default function Constellation() {
  const [a, b] = [NODES[MATCH[0]], NODES[MATCH[1]]];
  return (
    <div className="cl-constellation">
      <svg viewBox="0 0 560 500" role="img" aria-label="People from different fields connected by lines, with one highlighted match between a health researcher and a technologist">
        {WITHIN.map(([i, j]) => (
          <line key={`w${i}-${j}`} x1={NODES[i][0]} y1={NODES[i][1]} x2={NODES[j][0]} y2={NODES[j][1]} stroke="#2b3270" strokeWidth="1.2" />
        ))}
        {ACROSS.map(([i, j]) => (
          <line key={`a${i}-${j}`} x1={NODES[i][0]} y1={NODES[i][1]} x2={NODES[j][0]} y2={NODES[j][1]} stroke="#3a4287" strokeWidth="1" strokeDasharray="2 5" />
        ))}
        <line className="cl-match-line" x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke="#ffc470" strokeWidth="2" strokeLinecap="round" />
        {NODES.map(([x, y, r, f], i) => (
          <circle key={i} cx={x} cy={y} r={r} fill={FIELDS[f].color} opacity={i === MATCH[0] || i === MATCH[1] ? 1 : 0.85} />
        ))}
        {MATCH.map((i) => (
          <circle key={`p${i}`} className="cl-ping" cx={NODES[i][0]} cy={NODES[i][1]} r={NODES[i][2] + 2} fill="none" stroke="#ffc470" strokeWidth="1.5" />
        ))}
      </svg>
      <div className="cl-match-card">
        <p style={{ color: "#ffc470", fontWeight: 650 }}>Example match</p>
        <p style={{ marginTop: 4, color: "#eef0ff" }}>
          Ananya Rao, a public health researcher, and Daniel Kim, a product strategist, both want better research practice.
        </p>
      </div>
      <div className="cl-legend">
        {FIELDS.map((f) => (
          <span key={f.name}><i style={{ background: f.color }} />{f.name}</span>
        ))}
      </div>
    </div>
  );
}
