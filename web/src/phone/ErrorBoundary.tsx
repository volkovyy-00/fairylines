/**
 * Top-level phone error boundary: a client crash must never leave #root empty.
 * Fallback keeps a map host mounted and shows a small "data hiccup" note.
 */

import { Component, useEffect, useRef, type ErrorInfo, type ReactNode } from 'react';

import type { CreateMap, MapApi } from './mapTypes';

const HICCUP_COPY = 'data hiccup';

function HiccupFallback({ createMap }: { createMap: CreateMap }) {
  const mapEl = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapApi | null>(null);

  useEffect(() => {
    const el = mapEl.current;
    if (!el) return;
    let map: MapApi | null = null;
    try {
      map = createMap(el, { mode: 'phone', pixelRatioCap: 2 });
      mapRef.current = map;
    } catch {
      mapRef.current = null;
    }
    return () => {
      map?.destroy();
      mapRef.current = null;
    };
  }, [createMap]);

  return (
    <div className="fl-phone">
      <div
        ref={mapEl}
        className="fl-map slot-map"
        data-slot="map"
        aria-label="Map"
      />
      <p className="fl-hiccup" role="status">
        {HICCUP_COPY}
      </p>
    </div>
  );
}

type Props = {
  createMap: CreateMap;
  children: ReactNode;
};

type State = { crashed: boolean };

export class PhoneErrorBoundary extends Component<Props, State> {
  state: State = { crashed: false };

  static getDerivedStateFromError(): State {
    return { crashed: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error('PhoneApp render crash', error, info.componentStack);
  }

  render() {
    if (this.state.crashed) {
      return <HiccupFallback createMap={this.props.createMap} />;
    }
    return this.props.children;
  }
}
