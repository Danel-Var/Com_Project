function info = make_panel(specFile, outDir, opt)
%MAKE_PANEL  Draw one figure/panel from its JSON spec (outputs\figNN\data\*.json) and export it
%   at the exact printed size as <name>.eps (vector), <name>.png (600 dpi) and
%   <name>.fig, then check the result.
%
%   info = make_panel(specFile, outDir)       margins fitted to this panel's labels
%   info = make_panel(specFile, outDir, opt)  opt.margin  = [left bottom right top] (in)
%                                             opt.ylabelX = y-label offset from the axes (in)
%                                             opt.export  = false: lay out and measure only
%
%   Legend ("legend" in the spec):
%     show: true      inside the axes frame, where it covers no data (place_legend);
%                     the axis limits are never stretched to make room for it
%     show: "outside" one complete legend strip <figNN>_legend.* (column width),
%                     placed above the panels in LaTeX - for pairs whose legend
%                     does not fit inside either panel
%     show: false     no legend (e.g. the sibling panel of a pair)
%   Style comes from figstyle.m.

if nargin < 3, opt = struct(); end
st   = figstyle();
spec = jsondecode(fileread(specFile));
sz   = st.size.(spec.size);

fig = figure('Units', 'inches', 'Position', [1 1 sz], 'Color', 'w', 'Visible', 'off', ...
    'PaperUnits', 'inches', 'PaperPosition', [0 0 sz], 'PaperSize', sz);
closeFig = onCleanup(@() close(fig));
ax = axes(fig, 'Units', 'inches', 'Position', axes_box(sz, st.margin0));
ax.UserData = spec;
hold(ax, 'on');

% ---- data ----
ser = spec.series; if ~iscell(ser), ser = num2cell(ser); end
hData = gobjects(0); legRoles = {}; legTxt = {};
for i = 1:numel(ser)
    s = ser{i};
    hData(end+1) = draw_series(ax, s.x(:), s.y(:), st.role.(s.role), st, field_or(s, 'y_low', [])); %#ok<AGROW>
    if isfield(s, 'label') && ischar(s.label) && ~isempty(s.label)
        legRoles{end+1} = s.role; legTxt{end+1} = s.label; %#ok<AGROW>
    end
end
if has(spec, 'legend_extra')            % legend-only entries (e.g. a generic "WO EKF")
    ex = spec.legend_extra; if ~iscell(ex), ex = num2cell(ex); end
    for i = 1:numel(ex)
        legRoles{end+1} = ex{i}.role; legTxt{end+1} = ex{i}.label; %#ok<AGROW>
    end
end

% ---- axes ----
set(ax, 'XScale', spec.xscale, 'YScale', spec.yscale, 'FontSize', st.font, ...
    'LabelFontSizeMultiplier', 1, 'TitleFontSizeMultiplier', 1, ...
    'TickLabelInterpreter', st.interp, 'LineWidth', st.lwAxes, 'Box', 'on', ...
    'Layer', 'bottom', 'TickDir', 'in', 'Color', 'w', 'XColor', 'k', 'YColor', 'k', ...
    'XGrid', 'on', 'YGrid', 'on', 'GridLineStyle', '-', 'GridColor', 'k', ...
    'GridAlpha', st.gridAlpha, 'MinorGridLineStyle', '-', 'MinorGridColor', 'k', ...
    'MinorGridAlpha', st.minorGridAlpha, 'XMinorTick', 'off', 'YMinorTick', 'off');
if has(spec, 'xlim'), ax.XLim = spec.xlim(:).'; end
if has(spec, 'ylim'), ax.YLim = spec.ylim(:).'; end
if has(spec, 'xticks'), ax.XTick = spec.xticks(:).'; end
if has(spec, 'yticks'), ax.YTick = spec.yticks(:).'; end
if has(spec, 'yexponent'), ax.YAxis.Exponent = spec.yexponent; end
if has(spec, 'equal') && spec.equal, ax.DataAspectRatio = [1 1 1]; end
ax.XMinorGrid = minor_grid(ax.XScale, ax.XLim);
ax.YMinorGrid = minor_grid(ax.YScale, ax.YLim);
ax.XTickLabelRotation = 0; ax.YTickLabelRotation = 0;
set_tick_labels(ax);
xlabel(ax, spec.xlabel, 'Interpreter', st.interp, 'FontSize', st.font);
ylabel(ax, spec.ylabel, 'Interpreter', st.interp, 'FontSize', st.font);

% ---- optional in-plot text (e.g. 'Coherence time') ----
hText = gobjects(0);
if has(spec, 'textlabel')
    tl = spec.textlabel; if ~iscell(tl), tl = num2cell(tl); end
    for i = 1:numel(tl)
        t = tl{i};
        hText(end+1) = text(ax, t.x, t.y, t.s, 'Interpreter', st.interp, ...
            'FontSize', st.fontLeg, 'HorizontalAlignment', field_or(t, 'ha', 'left'), ...
            'VerticalAlignment', field_or(t, 'va', 'bottom')); %#ok<AGROW>
    end
end

% ---- legend inside the frame ----
lg = []; L = struct('show', false);
if has(spec, 'legend'), L = spec.legend; end
mode = legend_mode(L);
if strcmp(mode, 'inside') && ~isempty(legTxt)
    hLeg = legend_handles(ax, legRoles, st);
    lg = legend(ax, hLeg, legTxt, 'Interpreter', st.interp, 'FontSize', st.fontLeg, ...
        'NumColumns', field_or(L, 'ncol', 1), 'Box', 'on', 'EdgeColor', st.legEdge, ...
        'LineWidth', 0.4, 'Color', 'w', 'TextColor', 'k', 'AutoUpdate', 'off');
    lg.ItemTokenSize = st.legToken;
end

% ---- layout: margins fitted to the labels, legend placed last ----
auto = ~isfield(opt, 'margin');
if auto, mg = st.margin0; else, mg = opt.margin(:).'; end
legNote = '';
for it = 1:5
    set_axes_box(ax, sz, mg, st);
    if isfield(opt, 'ylabelX'), fix_ylabel(ax, opt.ylabelX); end
    if ~isempty(lg), legNote = place_legend(ax, lg, hData, hText, L, st); end
    if ~auto, break; end
    need = needed_margins(ax, st);
    if max(abs(need - mg)) < 0.004, break; end
    mg = need;
end
if strcmp(mode, 'outside'), legNote = 'legend strip above the panels'; end

group = regexp(spec.name, '^fig\d+', 'match', 'once');
info = struct('name', spec.name, 'size', spec.size, 'group', group, 'margin', mg, ...
    'need', needed_margins(ax, st), 'ylabelX', ylabel_x(ax), 'legend', legNote, ...
    'axes', ax.Position, 'limits', {{ax.XScale, ax.YScale, ax.XLim, ax.YLim, ax.XTick, ax.YTick}}, ...
    'check', struct('ok', true, 'msg', {{}}));
if ~field_or(opt, 'export', true), return; end

% ---- export at the exact printed size: EPS (vector), PNG, FIG ----
if ~exist(outDir, 'dir'), mkdir(outDir); end
base = fullfile(outDir, spec.name);
export_all(fig, base, st);
info.check = check_panel(ax, lg, hData, hText, st, sz, mg, base);
if contains(legNote, 'NO FREE SPOT')
    info.check.ok = false; info.check.msg{end+1} = 'legend does not fit inside';
end
if strcmp(mode, 'outside') && ~isempty(legTxt)
    legend_strip(legRoles, legTxt, L, fullfile(outDir, [group '_legend']), st);
end
end

% =========================================================================
function mode = legend_mode(L)
s = field_or(L, 'show', false);
if ischar(s) && strcmpi(s, 'outside'), mode = 'outside';
elseif islogical(s) && s,             mode = 'inside';
else,                                  mode = 'none'; end
end

function h = legend_handles(ax, roles, st)
% invisible stand-ins with exactly the styles of the plotted series
h = gobjects(1, numel(roles));
for i = 1:numel(roles), h(i) = draw_series(ax, NaN, NaN, st.role.(roles{i}), st); end
end

function legend_strip(roles, txt, L, base, st)
% One complete horizontal legend for a pair of panels, as its own graphic of
% column width (\includegraphics[width=\columnwidth]) placed above the panels.
W = st.size.single(1);
fig = figure('Units', 'inches', 'Position', [1 1 W 1], 'Color', 'w', 'Visible', 'off');
closeFig = onCleanup(@() close(fig));
ax = axes(fig, 'Units', 'inches', 'Position', [0 0 W 1], 'Visible', 'off');
hold(ax, 'on');
h = legend_handles(ax, roles, st);
lg = legend(ax, h, txt, 'Interpreter', st.interp, 'FontSize', st.fontLeg, ...
    'Orientation', 'horizontal', 'NumColumns', field_or(L, 'ncol', numel(txt)), ...
    'Box', 'on', 'EdgeColor', st.legEdge, 'LineWidth', 0.4, 'Color', 'w', 'TextColor', 'k', 'AutoUpdate', 'off');
lg.ItemTokenSize = st.legTokenStrip;
drawnow; lg.Units = 'inches'; lp = lg.Position;
H = lp(4) + 0.03;                                     % the strip is just the legend
fig.Position = [1 1 W H];
set(fig, 'PaperUnits', 'inches', 'PaperPosition', [0 0 W H], 'PaperSize', [W H]);
ax.Position = [0 0 W H];
lg.Position = [(W - lp(3)) / 2, (H - lp(4)) / 2, lp(3), lp(4)];
if lp(3) > W, warning('make_panel:strip', 'legend strip %s is wider than the column', base); end
export_all(fig, base, st);
end

function export_all(fig, base, st)
print(fig, [base '.eps'], '-depsc', '-vector', '-loose');
print(fig, [base '.png'], '-dpng', sprintf('-r%d', st.pngDpi));
fig.CreateFcn = 'set(gcbo, ''Visible'', ''on'')';   % the saved .fig opens visible
savefig(fig, [base '.fig']);
end

function h = draw_series(ax, x, y, r, st, yLow)
if nargin < 6, yLow = []; end
if field_or(r, 'steps', false), [x, y] = to_steps(x, y); end
if strcmp(field_or(r, 'kind', 'line'), 'fill')
    h = draw_fill(ax, x, y, yLow(:), r, st); return;
end
mk = r.marker; if numel(x) > st.maxMarkers, mk = 'none'; end
lw = st.lw; if strcmp(r.weight, 'thin'), lw = st.lwTrace; end
switch r.face
    case 'color', face = r.color;
    case 'white', face = 'w';
    otherwise,    face = 'none';
end
h = plot(ax, x, y, 'LineStyle', r.ls, 'Color', r.color, 'LineWidth', lw, ...
    'Marker', mk, 'MarkerSize', marker_size(mk, st), 'MarkerFaceColor', face, ...
    'MarkerEdgeColor', r.color);
end

function [xs, ys] = to_steps(x, y)
% Staircase coordinates: each value is held until the next x. With one more x
% than y, x are bin edges (histogram) and the outline is closed down to 0.
x = x(:); y = y(:);
if numel(x) == numel(y) + 1
    xs = [x(1); x(1); repelem(x(2:end-1), 2); x(end); x(end)];
    ys = [0; repelem(y, 2); 0];
else
    xs = repelem(x, 2); xs = xs(2:end);
    ys = repelem(y, 2); ys = ys(1:end-1);
end
end

function h = draw_fill(ax, x, y, yLow, r, st)
% Area between yLow and y (down to 0 when yLow is empty), behind every curve.
% The colour is already an opaque light tint, since EPS has no transparency.
if isempty(yLow), yLow = zeros(size(y)); end
h = patch(ax, [x; flipud(x)], [yLow; flipud(y)], r.color, ...
    'EdgeColor', field_or(r, 'edge', 'none'), 'LineWidth', st.lwTrace);
uistack(h, 'bottom');
end

function s = marker_size(mk, st)
% squares look larger and triangles smaller than circles of the same size
switch mk
    case 's',             s = 0.9 * st.ms;
    case {'d', '^', 'v'}, s = 1.1 * st.ms;
    otherwise,            s = st.ms;
end
end

function g = minor_grid(scale, lim)
% minor grid only on log axes of a few decades (denser would be clutter)
g = strcmp(scale, 'log') && log10(lim(2) / lim(1)) <= 3.5;
end

% =========================================================================
function set_tick_labels(ax)
% Explicit LaTeX tick labels: true minus signs and readable log labels
% (0.1, 0.2, 0.5 ... or 10^{-6} ... for wide ranges). Ticks are frozen.
% "ytick_label_every": k labels only every k-th decade (gridline on each).
spec = ax.UserData;
for a = 'XY'
    A = ax.([a 'Axis']);
    if a == 'Y' && has(spec, 'yexponent'), continue; end   % keep MATLAB's x10^n label
    t = A.TickValues;
    A.TickValues = t;
    pow = strcmp(A.Scale, 'log') && (min(t) < 1e-3 || max(t) >= 1e4);
    every = 1; if a == 'Y', every = field_or(spec, 'ytick_label_every', 1); end
    lab = cell(size(t));
    for i = 1:numel(t)
        if pow
            k = round(log10(t(i))); m = t(i) / 10^k;
            if mod(k, every) ~= 0,  lab{i} = '';
            elseif abs(m - 1) < 1e-9, lab{i} = sprintf('$10^{%d}$', k);
            else,                 lab{i} = sprintf('$%g{\\times}10^{%d}$', m, k); end
        else
            lab{i} = sprintf('$%.10g$', t(i));
        end
    end
    A.TickLabels = lab;
end
end

function set_axes_box(ax, sz, mg, st)
ax.Position = axes_box(sz, mg);
ax.TickLength = [1 1] * st.tickLen / max(ax.Position(3:4));
end

function p = axes_box(sz, mg)
p = [mg(1), mg(2), sz(1) - mg(1) - mg(3), sz(2) - mg(2) - mg(4)];
end

function need = needed_margins(ax, st)
drawnow;
need = max(ax.TightInset + st.pad, st.minMargin);
end

function x = ylabel_x(ax)
yl = ax.YLabel; u = yl.Units; yl.Units = 'inches'; x = yl.Position(1); yl.Units = u;
end

function fix_ylabel(ax, x)
% Same y-label distance from the axes in every panel of a paper figure.
yl = ax.YLabel; yl.Units = 'inches';
yl.Position = [x, ax.Position(4) / 2, 0];
end

% =========================================================================
function note = place_legend(ax, lg, hData, hText, L, st)
% Put the legend inside the axes frame where no line, marker or in-plot text
% lies under it. Candidates: the preferred anchors (legend.prefer), the other
% corners/edges, then a fine grid; the free spot closest to a preferred anchor
% wins. The axis limits are never changed: if nothing is free, the check fails
% and the spec should use show: "outside".
[w, h, mx, my] = legend_size(ax, lg, st);
P = obstacles(ax, hData, hText, st.legClear);
names = {'northeast', 'northwest', 'southwest', 'southeast', 'north', 'south', 'east', 'west'};
A = [1-w-mx 1-h-my; mx 1-h-my; mx my; 1-w-mx my; 0.5-w/2 1-h-my; 0.5-w/2 my; 1-w-mx 0.5-h/2; mx 0.5-h/2];
note = '';
if has(L, 'pos')                              % explicit position (axes-normalized corner)
    set_legend(ax, lg, L.pos(:).'); return;
end
rank = 3 + (1:numel(names));                  % non-preferred anchors after preferred ones
pref = {}; if has(L, 'prefer'), pref = cellstr(L.prefer); end
for k = 1:numel(pref), rank(strcmp(names, pref{k})) = k - 1; end
if w < 1 - 2*mx && h < 1 - 2*my
    [gx, gy] = meshgrid(linspace(mx, 1-w-mx, 49), linspace(my, 1-h-my, 49));
    C = [A; gx(:) gy(:)];
    cost = inf(size(C, 1), 1);
    for k = 1:numel(names)
        cost = min(cost, 0.3*rank(k) + hypot(C(:,1) - A(k,1), C(:,2) - A(k,2)));
    end
    [~, order] = sort(cost);
    for i = order(:).'
        if ~collides(P, C(i,:), w, h), set_legend(ax, lg, C(i,:)); return; end
    end
end
[~, k] = min(rank); set_legend(ax, lg, A(k, :));
note = 'NO FREE SPOT FOR LEGEND (use show: "outside")';
end

function [w, h, mx, my] = legend_size(ax, lg, st)
drawnow;
lg.Units = 'inches'; ap = ax.Position; lp = lg.Position;
w = lp(3) / ap(3); h = lp(4) / ap(4); mx = st.legGap / ap(3); my = st.legGap / ap(4);
end

function set_legend(ax, lg, p)
lg.Units = 'inches'; ap = ax.Position; lp = lg.Position;
lg.Position = [ap(1) + p(1)*ap(3), ap(2) + p(2)*ap(4), lp(3), lp(4)];
end

function c = collides(P, p, w, h)
c = any(P(:,1) > p(1) - P(:,3) & P(:,1) < p(1) + w + P(:,3) & ...
        P(:,2) > p(2) - P(:,4) & P(:,2) < p(2) + h + P(:,4));
end

function P = obstacles(ax, hData, hText, clearIn)
% Everything the legend must not cover, as points in axes-normalized
% coordinates with a half-size each: P = [x y rx ry]. Lines are sampled densely
% (straight in the plotted, possibly logarithmic, space); the half-size is half
% the line width, or the marker radius at data points, plus clearIn (inches).
ap = ax.Position; W = ap(3); H = ap(4);
fx = scale_fn(ax.XScale); fy = scale_fn(ax.YScale);
xl = fx(ax.XLim); yl = fy(ax.YLim);
P = zeros(0, 4);
for i = 1:numel(hData)
    hl = hData(i);
    if isa(hl, 'matlab.graphics.primitive.Patch')
        P = [P; area_points(hl, fx, fy, xl, yl, [clearIn/W clearIn/H])]; %#ok<AGROW>
        continue;
    end
    xn = (fx(hl.XData(:)) - xl(1)) / diff(xl);
    yn = (fy(hl.YData(:)) - yl(1)) / diff(yl);
    good = isfinite(xn) & isfinite(yn);
    rl = hl.LineWidth/2/72 + clearIn;
    rm = rl; if ~strcmp(hl.Marker, 'none'), rm = (hl.MarkerSize + hl.LineWidth)/2/72 + clearIn; end
    P = [P; xn(good) yn(good) repmat([rm/W rm/H], nnz(good), 1)]; %#ok<AGROW>
    if strcmp(hl.LineStyle, 'none'), continue; end
    k = find(good(1:end-1) & good(2:end));
    d = hypot((xn(k+1) - xn(k))*W, (yn(k+1) - yn(k))*H);   % segment lengths (in)
    n = max(2, ceil(d / 0.008));
    S = zeros(sum(n - 1), 2); r = 0;
    for j = 1:numel(k)
        t = (1:n(j)-1).' / n(j); q = k(j);
        S(r+1:r+n(j)-1, :) = [xn(q) + t*(xn(q+1) - xn(q)), yn(q) + t*(yn(q+1) - yn(q))];
        r = r + n(j) - 1;
    end
    P = [P; S repmat([rl/W rl/H], size(S, 1), 1)]; %#ok<AGROW>
end
for i = 1:numel(hText)
    t = hText(i); u = t.Units; t.Units = 'normalized'; e = t.Extent; t.Units = u;
    [gx, gy] = meshgrid(linspace(e(1), e(1) + e(3), 15), linspace(e(2), e(2) + e(4), 6));
    P = [P; gx(:) gy(:) repmat([clearIn/W clearIn/H], numel(gx), 1)]; %#ok<AGROW>
end
P = P(P(:,1) > -0.1 & P(:,1) < 1.1 & P(:,2) > -0.1 & P(:,2) < 1.1, :);   % visible part
end

function P = area_points(hp, fx, fy, xl, yl, r)
% A filled area as obstacle: a fine grid of points inside its outline.
xn = (fx(hp.XData(:)) - xl(1)) / diff(xl);
yn = (fy(hp.YData(:)) - yl(1)) / diff(yl);
good = isfinite(xn) & isfinite(yn);
[gx, gy] = meshgrid(linspace(0, 1, 120));
in = inpolygon(gx(:), gy(:), xn(good), yn(good));
P = [gx(in) gy(in) repmat(r, nnz(in), 1)];
end

function f = scale_fn(scale)
if strcmp(scale, 'log'), f = @log10; else, f = @(v) v; end
end

% =========================================================================
function chk = check_panel(ax, lg, hData, hText, st, sz, mg, base)
% Verify the exported panel: exact EPS size, nothing clipped, tick labels
% horizontal and not overlapping, legend inside the frame and covering no data.
msg = {};
bb = eps_bbox([base '.eps']); want = [0 0 round(72*sz)];
if numel(bb) ~= 4 || any(abs(bb - want) > 1)
    msg{end+1} = sprintf('EPS bbox %s (want %s)', mat2str(bb), mat2str(want));
end
drawnow;
if any(ax.TightInset > mg + 0.002), msg{end+1} = 'labels clipped'; end
msg = [msg tick_problems(ax, st)];
ap = ax.Position;
if ~isempty(lg)
    lp = lg.Position;   % inches (set_legend)
    if lp(1) < ap(1) || lp(2) < ap(2) || lp(1) + lp(3) > ap(1) + ap(3) || lp(2) + lp(4) > ap(2) + ap(4)
        msg{end+1} = 'legend outside the frame';
    end
    P = obstacles(ax, hData, hText, 0);
    p = [(lp(1) - ap(1)) / ap(3), (lp(2) - ap(2)) / ap(4)];
    if collides(P, p, lp(3) / ap(3), lp(4) / ap(4)), msg{end+1} = 'legend covers data'; end
end
for i = 1:numel(hText)
    t = hText(i); t.Units = 'normalized'; e = t.Extent; t.Units = 'data';
    if e(1) < 0 || e(2) < 0 || e(1) + e(3) > 1 || e(2) + e(4) > 1, msg{end+1} = 'text outside the frame'; end %#ok<AGROW>
end
chk = struct('ok', isempty(msg), 'msg', {msg});
end

function msg = tick_problems(ax, st)
msg = {};
ap = ax.Position;
for a = 'XY'
    A = ax.([a 'Axis']);
    if A.TickLabelRotation ~= 0, msg{end+1} = sprintf('%s tick labels rotated', a); end %#ok<AGROW>
    t = A.TickValues(:); lab = A.TickLabels;
    in = t >= A.Limits(1) & t <= A.Limits(2) & ~cellfun(@isempty, lab(:));
    t = t(in); lab = lab(in);
    if numel(t) < 2, continue; end
    f = scale_fn(A.Scale); lim = f(A.Limits);
    p = (f(t) - lim(1)) / diff(lim);
    e = zeros(numel(t), 2);
    for i = 1:numel(t)
        tx = text(ax, 0, 0, lab{i}, 'Units', 'inches', 'Interpreter', st.interp, 'FontSize', st.font);
        x = tx.Extent; e(i, :) = x(3:4); delete(tx);
    end
    if a == 'X', c = p * ap(3); s = e(:, 1); minGap = 0.02;   % >= 1.4 pt between labels
    else,        c = p * ap(4); s = 0.75 * e(:, 2); minGap = 0; end   % extents include leading
    gap = (c(2:end) - s(2:end)/2) - (c(1:end-1) + s(1:end-1)/2);
    if any(gap < minGap), msg{end+1} = sprintf('%s tick labels overlap', a); end %#ok<AGROW>
end
end

function bb = eps_bbox(file)
bb = [];
fid = fopen(file, 'r'); if fid < 0, return; end
c = onCleanup(@() fclose(fid));
for i = 1:60
    l = fgetl(fid); if ~ischar(l), break; end
    tok = regexp(l, '^%%BoundingBox:\s*(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)', 'tokens', 'once');
    if ~isempty(tok), bb = str2double(tok); return; end
end
end

% =========================================================================
function tf = has(s, f)
tf = isstruct(s) && isfield(s, f) && ~isempty(s.(f));
end

function v = field_or(s, f, v)
if has(s, f), v = s.(f); end
end
