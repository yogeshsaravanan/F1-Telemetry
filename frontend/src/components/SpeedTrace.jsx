import { LineChart, Line, XAxis, YAxis, ResponsiveContainer, Tooltip, CartesianGrid } from "recharts";

export default function SpeedTrace({ data }) {
  return (
    <ResponsiveContainer width="100%" height={220}>
      <LineChart data={data} margin={{ top: 5, right: 10, left: -18, bottom: 0 }}>
        <CartesianGrid stroke="#232834" vertical={false} />
        <XAxis dataKey="ts" tick={{ fill: "#7d8694", fontSize: 11 }} stroke="#232834"
          tickFormatter={(t) => `${Number(t).toFixed(0)}s`} minTickGap={40} />
        <YAxis tick={{ fill: "#7d8694", fontSize: 11 }} stroke="#232834" domain={[0, 360]} />
        <Tooltip contentStyle={{ background: "#171b24", border: "1px solid #232834", borderRadius: 8, fontSize: 12 }}
          labelFormatter={(t) => `t = ${Number(t).toFixed(1)}s`} />
        <Line type="monotone" dataKey="speed" stroke="#2dd4bf" strokeWidth={2} dot={false} isAnimationActive={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}
