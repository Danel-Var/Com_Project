function nBad = make_figures_from_dir(dataDir, outDir)
%MAKE_FIGURES_FROM_DIR  Build every panel of one figure folder: dataDir/*.json -> outDir/<name>.eps / .png / .fig
%   Called by the simulator (python main.py --fig N / --draw N) with outputs\figNN\data and outputs\figNN\matlab:
%     matlab -batch "make_figures_from_dir('<...>\data', '<...>\matlab')"
%   Each JSON is one panel: the formatting of the paper (config\figs_config\panels\<name>.json) plus the
%   simulation results in "series" [{x, y, role, label, optional y_low}]. Style comes from figstyle.m.
%
%   Pass 1 lays out every panel and measures the margins its labels need.
%   Pass 2 renders every panel with the largest margins of its paper figure, so side-by-side panels get
%   identical axes that line up. Each output is then checked: exact EPS size, nothing clipped, horizontal
%   non-overlapping tick labels, legend inside the frame covering no data, and identical limits/ticks/scales
%   for side-by-side panels (a)/(b) and (c)/(d). Returns the number of panels that need attention.

if ~exist(outDir, 'dir'), mkdir(outDir); end
files = dir(fullfile(dataDir, '*.json'));
n = numel(files);

fprintf('Pass 1/2: measuring %d panels...\n', n);
meas = cell(n, 1);
for k = 1:n
    try
        meas{k} = make_panel(fullfile(dataDir, files(k).name), outDir, struct('export', false));
    catch err
        fprintf(2, '  FAILED %s: %s (%s, line %d)\n', files(k).name, err.message, ...
            err.stack(1).name, err.stack(1).line);
    end
end

% one set of margins and one y-label offset per paper figure
G = containers.Map();
for k = 1:n
    m = meas{k}; if isempty(m), continue; end
    if isKey(G, m.group)
        g = G(m.group);
        g.margin = max(g.margin, m.need); g.ylabelX = min(g.ylabelX, m.ylabelX);
        G(m.group) = g;
    else
        G(m.group) = struct('margin', m.need, 'ylabelX', m.ylabelX);
    end
end

fprintf('Pass 2/2: rendering EPS + PNG + FIG...\n');
delete(fullfile(outDir, 'fig*_legend.*'));   % legend strips are rebuilt below
res = cell(n, 1);
for k = 1:n
    if isempty(meas{k}), continue; end
    g = G(meas{k}.group);
    try
        res{k} = make_panel(fullfile(dataDir, files(k).name), outDir, ...
            struct('margin', g.margin, 'ylabelX', g.ylabelX));
    catch err
        fprintf(2, '  FAILED %s: %s (%s, line %d)\n', files(k).name, err.message, ...
            err.stack(1).name, err.stack(1).line);
    end
end

% side-by-side panels, (a)|(b) and (c)|(d), must share limits, ticks and scales
for k = 1:n
    r = res{k}; if isempty(r), continue; end
    tok = regexp(r.name, '^(fig\d+)([ac])_', 'tokens', 'once');
    if isempty(tok), continue; end
    right = [tok{1} char(tok{2} + 1) '_'];
    j = find(cellfun(@(q) ~isempty(q) && startsWith(q.name, right), res), 1);
    if ~isempty(j) && ~isequal(r.limits, res{j}.limits)
        res{k}.check.ok = false;
        res{k}.check.msg{end+1} = sprintf('axes differ from %s (limits/ticks/scales)', res{j}.name);
    end
end

fprintf('\n%-30s %-6s %-24s %s\n', 'panel', 'size', 'margins l/b/r/t (in)', 'checks');
nBad = 0;
for k = 1:n
    r = res{k};
    if isempty(r)
        nBad = nBad + 1; fprintf(2, '%-30s FAILED\n', files(k).name); continue;
    end
    status = 'OK';
    if ~r.check.ok, status = strjoin(r.check.msg, '; '); nBad = nBad + 1; end
    fprintf('%-30s %-6s %-24s %s  %s\n', r.name, r.size, ...
        sprintf('%.2f/%.2f/%.2f/%.2f', r.margin), status, r.legend);
end
if nBad == 0
    fprintf('\nAll %d panels built and checked: OK. Files are in %s\n', n, outDir);
else
    fprintf(2, '\n%d of %d panels need attention (see above).\n', nBad, n);
end
end
