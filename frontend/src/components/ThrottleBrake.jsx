import { AreaChart, Area, XAxis, YAxis, ResponsiveContainer, Tooltip, CartesianGrid } from "recharts";

export default function ThrottleBrake({ data }) {
  return (
    <ResponsiveContainer width="100%" height={220}>
      <AreaChart data={data} margin={{ top: 5, right: 10, left: -18, bottom: 0 }}>
        <CartesianGrid stroke="#232834" vertical={false} />
        <XAxis dataKey="ts" tick={{ fill: "#7d8694", fontSize: 11 }} stroke="#232834"
          tickFormatter={(t) => `${Number(t).toFixed(0)}s`} minTickGap={40} />
        <YAxis tick={{ fill: "#7d8694", fontSize: 11 }} stroke="#232834" domain={[0, 100]} />
        <Tooltip contentStyle={{ background: "#171b24", border: "1px solid #232834", borderRadius: 8, fontSize: 12 }}
          labelFormatter={(t) => `t = ${Number(t).toFixed(1)}s`} />
        <Area type="monotone" dataKey="throttle" stroke="#22c55e" fill="rgba(34,197,94,0.18)" strokeWidth={2} dot={false} isAnimationActive={false} />
        <Area type="monotone" dataKey="brake" stroke="#e10600" fill="rgba(225,6,0,0.18)" strokeWidth={2} dot={false} isAnimationActive={false} />
      </AreaChart>
    </ResponsiveContainer>
  );
}
