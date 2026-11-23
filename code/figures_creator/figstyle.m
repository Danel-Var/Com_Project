function st = figstyle()
%FIGSTYLE  Shared style for all paper figures (IEEEtran journal, two columns).
%   All sizes are FINAL printed sizes and the files are included at scale 1:
%     single figure : \includegraphics[width=\columnwidth]{...}       (3.5 in)
%     panel         : \includegraphics[width=\linewidth]{...} inside a
%                     0.48\linewidth subfigure                         (1.68 in)
%   so 8 pt here is 8 pt in the paper, in single figures and panels alike.
%   Edit this file to change the look of ALL figures at once.

% ---- figure sizes [width height] in inches ----
st.size.single = [3.50 2.45];
st.size.panel  = [1.68 1.62];

% ---- fonts (pt): identical in every figure ----
st.font    = 8;        % axis labels and tick labels (= IEEE caption size)
st.fontLeg = 7;        % legend and in-plot text
st.interp  = 'latex';  % LaTeX for all text, tick labels included

% ---- lines and markers (pt): identical in every figure ----
st.lw       = 1.6;     % curves (bold)
st.lwTrace  = 0.7;     % long oscillating traces (pole-sway time series)
st.ms       = 4.5;     % marker size
st.lwAxes   = 0.6;     % axes box and ticks
st.tickLen  = 0.045;   % tick length (in), same printed length everywhere
st.maxMarkers = 30;    % series with more points are drawn without markers

% ---- grid ----
st.gridAlpha      = 0.14;
st.minorGridAlpha = 0.06;

% ---- legend ----
st.legToken = [15 6];          % length/height of the line sample (pt)
st.legTokenStrip = [24 6];     % longer samples in legend strips (dash pattern visible)
st.legEdge  = [0.55 0.55 0.55];
st.legGap   = 0.035;           % min. distance legend <-> axes frame (in)
st.legClear = 0.012;           % extra clearance legend <-> data (in)

% ---- layout / export ----
st.margin0 = [0.45 0.36 0.08 0.06];   % first guess [left bottom right top] (in)
st.pad     = [0.025 0.045 0.035 0.03]; % white space kept around the labels (in);
                                       % bottom: room for LaTeX descenders (N_rf)
st.minMargin = [0 0 0.065 0.065];      % markers on the right/top frame are never cut
st.pngDpi  = 600;

% ---- bold colour-blind-safe palette ----
% Checked with the Machado (2009) CVD model in OKLab: every pair stays apart
% (dE >= 10.5 for protan/deutan/tritan, >= 25 for normal vision), and each
% colour keeps its own marker and line style so the figures also work in grey.
c.black  = [0 0 0];
c.verm   = hex('#E8590C');   % vermillion
c.blue   = hex('#0B5ED7');   % blue
c.green  = hex('#00A06B');   % bluish green
c.purple = hex('#B5179E');   % magenta-purple
% EKF (W EKF) in orange and H-MUSIC alone (WO EKF) in green, as first used in Fig. 10;
% the sweeps tell the sigma_r^2 curves apart by yellow / red / blue
c.orange      = hex('#FF7400');   % W EKF
c.orangeLight = hex('#FFAA00');   % W EKF, sigma_r^2 = 0.2
c.red         = hex('#D7191C');   % W EKF, sigma_r^2 = 0.5
st.c = c;

% ---- roles: one style per meaning, used consistently in ALL figures ----
%   face: 'color' = filled marker, 'white' = open marker, weight: 'bold'|'thin'
role = @(col, ls, mk, face, weight) struct('color', col, 'ls', ls, 'marker', mk, ...
    'face', face, 'weight', weight);
R = struct();
R.wo      = role(c.green,  '-',  'o', 'white', 'bold');   % H-MUSIC alone (WO EKF)
R.w02     = role(c.orangeLight, '-', 's', 'color', 'bold');   % W EKF, sigma_r^2 = 0.2
R.w05     = role(c.red,    '-',  'd', 'color', 'bold');   % W EKF, sigma_r^2 = 0.5 (nominal)
R.w10     = role(c.blue,   '-',  '^', 'color', 'bold');   % W EKF, sigma_r^2 = 1
R.trace   = role(c.blue,   '-',  'none', 'none', 'thin'); % pole-sway traces (Fig. 3)
R.main_marker = role(c.blue, '-', 'o', 'color', 'bold');  % single curve with markers (Fig. 4)
R.ap1     = role(c.blue,   '-',  'o', 'color', 'bold');   % aperture 1 (Fig. 5)
R.ap2     = role(c.verm,   '-',  's', 'color', 'bold');   % aperture 2
R.ap3     = role(c.green,  '-',  '^', 'color', 'bold');   % aperture 3
R.coh     = role(c.black,  ':',  'none', 'none', 'bold'); % coherence-time reference (Fig. 6)
R.w_d005  = role(c.purple, '-',  'none', 'none', 'bold'); % Fig. 6: colour = grid resolution,
R.wo_d005 = role(c.purple, '--', 'none', 'none', 'bold'); %   solid = W EKF, dashed = WO EKF
R.w_d01   = role(c.blue,   '-',  'none', 'none', 'bold');
R.wo_d01  = role(c.blue,   '--', 'none', 'none', 'bold');
R.w_d08   = role(c.verm,   '-',  'none', 'none', 'bold');
R.wo_d08  = role(c.verm,   '--', 'none', 'none', 'bold');
R.d01     = role(c.blue,   '-',  'none', 'none', 'bold');
R.d08     = role(c.verm,   '-',  'none', 'none', 'bold');
R.w_generic  = role(c.black, '-',  'none', 'none', 'bold'); % legend-only: "W EKF"
R.wo_generic = role(c.black, '--', 'none', 'none', 'bold'); % legend-only: "WO EKF"
R.wo_line = role(c.green,  '-',  'none', 'none', 'bold'); % Fig. 8
R.w_line  = role(c.orange, '-',  'none', 'none', 'bold');
% DOA over time (Figs. 7, 10) and the error histogram (Fig. 16)
%   steps: drawn as a staircase (each value held until the next sample, or x = bin edges)
%   kind 'fill': an area (y_low .. y), drawn behind the curves in an opaque light tint
%   (EPS has no transparency); 'edge' is its outline colour
R.true_angle = role(c.blue,  '-',  'none', 'none', 'bold');   % true angle
R.wo_steps   = role(c.green, '-',  'none', 'none', 'bold');   % H-MUSIC alone, a grid value per scan
R.wo_steps.steps = true;
R.w_track    = role(c.orange, '-', 'none', 'none', 'bold');   % EKF estimate
R.ci_band    = role(tint(c.orange, 0.3), 'none', 'none', 'none', 'thin');   % EKF 95% confidence band
R.ci_band.kind = 'fill';
R.wo_hist    = role(tint(c.green, 0.5), '-', 'none', 'none', 'thin');   % error histogram, WO EKF outline (light)
R.wo_hist.steps = true;
R.w_hist     = role(tint(c.orange, 0.3), '-', 'none', 'none', 'thin');   % error histogram, W EKF bars (light)
R.w_hist.kind = 'fill'; R.w_hist.steps = true; R.w_hist.edge = tint(c.orange, 0.6);
R.wo_fit     = role(c.green,  '-', 'none', 'none', 'bold');   % folded Gaussian fit over the WO EKF histogram
R.w_fit      = role(c.orange, '-', 'none', 'none', 'bold');   % folded Gaussian fit over the W EKF histogram
R.threshold  = role(c.black, ':',  'none', 'none', 'bold');   % outage threshold Delta theta_max
st.role = R;
end

function rgb = tint(rgb, amount)
% the colour at this strength over white paper, as an opaque colour
rgb = 1 - amount * (1 - rgb);
end

function rgb = hex(h)
h = strrep(h, '#', '');
rgb = [hex2dec(h(1:2)) hex2dec(h(3:4)) hex2dec(h(5:6))] / 255;
end
