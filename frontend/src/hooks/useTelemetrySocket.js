import { useEffect, useRef, useState, useCallback } from "react";
import { wsUrl } from "../api/client";

/**
 * Subscribes to the live telemetry WebSocket.
 *
 * High-frequency frames are accumulated in a ref and flushed to React state
 * once per animation frame. This decouples the network cadence (which can be
 * hundreds of frames/sec on accelerated replay) from the render loop, so the
 * browser never re-renders more than ~60x/sec regardless of stream rate.
 */
export function useTelemetrySocket(maxPoints = 600) {
  const [connected, setConnected] = useState(false);
  const [latest, setLatest] = useState(null);
  const [buffer, setBuffer] = useState([]);

  const incoming = useRef([]);   // frames awaiting flush
  const bufRef = useRef([]);     // authoritative rolling buffer
  const rafRef = useRef(null);
  const socketRef = useRef(null);

  const flush = useCallback(() => {
    if (incoming.current.length) {
      const next = bufRef.current.concat(incoming.current);
      bufRef.current = next.slice(-maxPoints);
      incoming.current = [];
      setBuffer(bufRef.current);
      setLatest(bufRef.current[bufRef.current.length - 1]);
    }
    rafRef.current = requestAnimationFrame(flush);
  }, [maxPoints]);

  useEffect(() => {
    rafRef.current = requestAnimationFrame(flush);
    let ws;
    let keepAlive;
    let retry;

    const connect = () => {
      ws = new WebSocket(wsUrl());
      socketRef.current = ws;

      ws.onopen = () => {
        setConnected(true);
        keepAlive = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) ws.send("ping");
        }, 15000);
      };
      ws.onmessage = (ev) => {
        const msg = JSON.parse(ev.data);
        if (msg.type === "backfill") {
          bufRef.current = msg.samples.slice(-maxPoints);
          setBuffer(bufRef.current);
        } else if (msg.type === "sample") {
          incoming.current.push(msg);
        }
      };
      ws.onclose = () => {
        setConnected(false);
        clearInterval(keepAlive);
        retry = setTimeout(connect, 1500);
      };
      ws.onerror = () => ws.close();
    };

    connect();
    return () => {
      cancelAnimationFrame(rafRef.current);
      clearInterval(keepAlive);
      clearTimeout(retry);
      if (ws) ws.close();
    };
  }, [flush, maxPoints]);

  return { connected, latest, buffer };
}
