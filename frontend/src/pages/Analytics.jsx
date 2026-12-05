
import { useEffect, useState } from "react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  LineChart,
  Line
} from "recharts";

import { api } from "../services/api.js";
import { Card, Alert } from "../components/ui.jsx";

const show = (v, unit = "") =>
  v === null || v === undefined ? "No data yet" : v + unit;

function Stat({ label, value }) {
  return (
    <Card className="flex min-w-0 flex-col justify-between gap-3">
      <p className="text-sm font-normal leading-relaxed text-[#62695D]">
        {label}
      </p>

      <p className="break-words text-2xl font-medium text-[#D36135] sm:text-3xl">
        {value}
      </p>
    </Card>
  );
}

function EmptyChart() {
  return (
    <p className="py-10 text-center text-sm text-[#858B7D]">
      No data available yet
    </p>
  );
}

function Bars({ title, data = [], x = "name" }) {
  return (
    <Card>
      <h3 className="mb-4 text-base font-medium text-[#343A32]">
        {title}
      </h3>

      {!data || data.length === 0 ? (
        <EmptyChart />
      ) : (
        <ResponsiveContainer width="100%" height={260}>
          <BarChart
            data={data}
            layout="vertical"
            margin={{ top: 5, left: 5, right: 15, bottom: 5 }}
          >
            <CartesianGrid
              stroke="#E4E9DC"
              strokeDasharray="3 3"
              horizontal={false}
            />

            <XAxis
              type="number"
              allowDecimals={false}
              tick={{ fill: "#62695D", fontSize: 12 }}
              axisLine={{ stroke: "#D5E2CC" }}
              tickLine={false}
            />

            <YAxis
              type="category"
              dataKey={x}
              width={145}
              tick={{ fill: "#454B40", fontSize: 12 }}
              axisLine={false}
              tickLine={false}
            />

            <Tooltip
              contentStyle={{
                backgroundColor: "#FFFDF6",
                border: "1px solid #D5E2CC",
                borderRadius: "12px",
                color: "#343A32",
                fontSize: "13px"
              }}
              cursor={{ fill: "#EAF2E3" }}
            />

            <Bar
              dataKey="count"
              fill="#D36135"
              radius={[0, 6, 6, 0]}
              isAnimationActive={false}
            />
          </BarChart>
        </ResponsiveContainer>
      )}
    </Card>
  );
}

export default function Analytics({ mode, view }) {
  const [d, setD] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let live = true;

    setD(null);
    setError("");
    setLoading(true);

    api.analytics(mode)
      .then((r) => {
        if (live) setD(r);
      })
      .catch((e) => {
        if (live) setError(e.message);
      })
      .finally(() => {
        if (live) setLoading(false);
      });

    return () => {
      live = false;
    };
  }, [mode]);

  if (loading) {
    return (
      <div className="rounded-2xl border border-[#D5E2CC] bg-[#FFFDF6] px-5 py-10 text-center">
        <div className="mx-auto mb-3 h-6 w-6 animate-spin rounded-full border-2 border-[#D5E2CC] border-t-[#D36135]" />

        <p className="text-sm text-[#62695D]">
          Loading analytics...
        </p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-2xl border border-[#D5E2CC] bg-[#FFFDF6] p-5">
        <Alert>{error}</Alert>
      </div>
    );
  }

  if (!d) return null;

  const langs = [
    { name: "Telugu", count: d.telugu || 0 },
    { name: "English", count: d.english || 0 }
  ];

  return (
    <div className="space-y-6">

      {/* Statistics */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">

        {view === "overview" ? (
          <>
            <Stat
              label="Total conversations"
              value={show(d.conversations)}
            />

            <Stat
              label="Total voice queries"
              value={show(d.voice_queries)}
            />

            <Stat
              label="Telugu queries"
              value={show(d.telugu)}
            />

            <Stat
              label="English queries"
              value={show(d.english)}
            />

            <Stat
              label="Successful retrieval rate"
              value={show(d.retrieval_rate, "%")}
            />

            <Stat
              label="Average response time"
              value={show(d.avg_response_ms, " ms")}
            />
          </>
        ) : (
          <>
            <Stat
              label="Voice interactions"
              value={show(d.voice_queries)}
            />

            <Stat
              label="Speech recognition success (server Whisper)"
              value={show(d.stt_success_rate, "%")}
            />
          </>
        )}
      </div>

      {/* Overview charts */}
      {view === "overview" ? (
        <Bars
          title="Most requested schemes"
          data={d.top_schemes || []}
        />
      ) : (
        <>
          <Bars
            title="Language distribution (all queries)"
            data={langs}
          />

          <Bars
            title="Commonly detected topics"
            data={d.topics || []}
          />

          {/* Daily interactions */}
          <Card>
            <h3 className="mb-4 text-base font-medium text-[#343A32]">
              Daily interactions
            </h3>

            {!d.daily || d.daily.length === 0 ? (
              <EmptyChart />
            ) : (
              <ResponsiveContainer width="100%" height={260}>
                <LineChart
                  data={d.daily}
                  margin={{ top: 10, right: 15, left: 0, bottom: 5 }}
                >
                  <CartesianGrid
                    stroke="#E4E9DC"
                    strokeDasharray="3 3"
                  />

                  <XAxis
                    dataKey="date"
                    tick={{ fill: "#62695D", fontSize: 12 }}
                    axisLine={{ stroke: "#D5E2CC" }}
                    tickLine={false}
                  />

                  <YAxis
                    allowDecimals={false}
                    tick={{ fill: "#62695D", fontSize: 12 }}
                    axisLine={false}
                    tickLine={false}
                  />

                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#FFFDF6",
                      border: "1px solid #D5E2CC",
                      borderRadius: "12px",
                      color: "#343A32",
                      fontSize: "13px"
                    }}
                  />

                  <Line
                    dataKey="count"
                    stroke="#7FB069"
                    strokeWidth={2.5}
                    dot={{ fill: "#D36135", strokeWidth: 0, r: 3 }}
                    activeDot={{ r: 5, fill: "#D36135" }}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            )}
          </Card>
        </>
      )}
    </div>
  );
}
