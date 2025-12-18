declare module 'react-plotly.js' {
  import { Component } from 'react';

  interface PlotData {
    x?: any[];
    y?: any[];
    z?: any[];
    type?: 'scatter' | 'bar' | 'box' | 'heatmap' | 'surface' | 'mesh3d' | 'scatter3d' | 'scattergeo' | 'choropleth' | 'scattergl' | 'parcoords' | 'scattermapbox' | 'sankey' | 'table' | 'pie' | 'sunburst' | 'treemap' | 'icicle' | 'funnel' | 'funnelarea' | 'waterfall' | 'histogram' | 'histogram2d' | 'histogram2dcontour' | 'contour' | 'scatterternary' | 'violin' | 'image' | 'candlestick' | 'ohlc' | 'scatter3d' | 'surface' | 'isosurface' | 'volume' | 'mesh3d' | 'cone' | 'streamtube' | 'scatterpolar' | 'scatterpolargl' | 'barpolar' | 'area';
    mode?: 'lines' | 'markers' | 'text' | 'lines+markers' | 'lines+text' | 'markers+text' | 'lines+markers+text' | 'none';
    name?: string;
    text?: string | string[];
    textposition?: string;
    marker?: {
      color?: string | string[] | number[];
      size?: number | number[];
      symbol?: string | string[];
      line?: {
        color?: string | string[];
        width?: number | number[];
      };
      opacity?: number;
    };
    line?: {
      color?: string;
      width?: number;
      dash?: 'solid' | 'dot' | 'dash' | 'longdash' | 'dashdot' | 'longdashdot';
      shape?: 'linear' | 'spline' | 'hv' | 'vh' | 'hvh' | 'vhv';
    };
    fill?: 'none' | 'tozeroy' | 'tozerox' | 'tonexty' | 'tonextx' | 'toself' | 'tonext';
    fillcolor?: string;
    hovertemplate?: string;
    hoverinfo?: string;
    showlegend?: boolean;
    visible?: boolean | 'legendonly';
    opacity?: number;
    boxpoints?: 'all' | 'outliers' | 'suspectedoutliers' | false;
    jitter?: number;
    pointpos?: number;
    [key: string]: any;
  }

  interface Layout {
    title?: string | { text?: string; [key: string]: any };
    xaxis?: {
      title?: string | { text?: string; [key: string]: any };
      type?: 'linear' | 'log' | 'date' | 'category' | 'multicategory';
      range?: [number, number];
      autorange?: boolean | 'reversed';
      gridcolor?: string;
      showgrid?: boolean;
      zeroline?: boolean;
      [key: string]: any;
    };
    yaxis?: {
      title?: string | { text?: string; [key: string]: any };
      type?: 'linear' | 'log' | 'date' | 'category' | 'multicategory';
      range?: [number, number];
      autorange?: boolean | 'reversed';
      gridcolor?: string;
      showgrid?: boolean;
      zeroline?: boolean;
      [key: string]: any;
    };
    width?: number;
    height?: number;
    margin?: {
      l?: number;
      r?: number;
      t?: number;
      b?: number;
      pad?: number;
    };
    paper_bgcolor?: string;
    plot_bgcolor?: string;
    showlegend?: boolean;
    legend?: {
      x?: number;
      y?: number;
      orientation?: 'v' | 'h';
      [key: string]: any;
    };
    hovermode?: 'closest' | 'x' | 'y' | 'x unified' | 'y unified' | false;
    [key: string]: any;
  }

  interface Config {
    displayModeBar?: boolean;
    displaylogo?: boolean;
    modeBarButtonsToRemove?: string[];
    modeBarButtonsToAdd?: string[];
    toImageButtonOptions?: any;
    [key: string]: any;
  }

  interface PlotProps {
    data: Partial<PlotData>[];
    layout?: Partial<Layout>;
    config?: Partial<Config>;
    style?: React.CSSProperties;
    className?: string;
    onInitialized?: (figure: any, graphDiv: HTMLElement) => void;
    onUpdate?: (figure: any, graphDiv: HTMLElement) => void;
    onPurge?: (figure: any, graphDiv: HTMLElement) => void;
    onError?: (err: any) => void;
    onSelected?: (eventData: any) => void;
    onDeselect?: () => void;
    onHover?: (eventData: any) => void;
    onUnhover?: (eventData: any) => void;
    onClick?: (eventData: any) => void;
    onDoubleClick?: () => void;
    onRedraw?: () => void;
    onAnimated?: () => void;
    onAnimatingFrame?: (eventData: any) => void;
    onAnimationInterrupted?: () => void;
    onAutoSize?: () => void;
    onBeforeExport?: () => void;
    onAfterExport?: () => void;
    onBeforePlot?: () => void;
    onPlotlyClick?: (eventData: any) => void;
    onPlotlyHover?: (eventData: any) => void;
    onPlotlyUnhover?: (eventData: any) => void;
    onPlotlySelected?: (eventData: any) => void;
    onPlotlyDeselect?: () => void;
    onPlotlyDoubleClick?: () => void;
    onPlotlyRedraw?: () => void;
    onPlotlyRelayout?: (eventData: any) => void;
    onPlotlyRestyle?: (eventData: any) => void;
    onPlotlyAnimated?: () => void;
    onPlotlyAnimatingFrame?: (eventData: any) => void;
    onPlotlyAnimationInterrupted?: () => void;
    onPlotlyAutoSize?: () => void;
    onPlotlyBeforeExport?: () => void;
    onPlotlyAfterExport?: () => void;
    onPlotlyBeforePlot?: () => void;
    revision?: number;
    divId?: string;
    useResizeHandler?: boolean;
    debug?: boolean;
  }

  export default class Plot extends Component<PlotProps> {}
}