-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV line check (测线): curl latency probing for the line picker, the
-- per-URL timing store (7-day TTL, negative sentinels) and the sorted picker
-- display order.  Extracted from tv.lua (AUDIT-4 R2).  Loadable on its own:
-- require("linecheck"); the caller hands in the shared context via .new(env).
local M = {}

function M.new(env)
  local state = env.state
  local Config, Util, log = env.Config, env.Util, env.log
  local api = {}

  -- Line-check result sentinels stored in lt.ms (negative; healthy results are
  -- milliseconds >= 0). They persist and age out like real measurements, and
  -- fastest_line_index ignores them.
  local LINE_TIMEOUT, LINE_FAILED, LINE_UNSUPPORTED = -1, -2, -3
  local LINE_TTL = 7 * 24 * 60 * 60

  -- P5: curl can only time HTTP(S); other allowed schemes (rtmp, rtsp, udp, ...)
  -- are reported as 不支持测速 instead of a meaningless failure.
  local function probeable(url)
    local scheme = tostring(url or ""):match("^(%a[%w+.-]*)://")
    scheme = scheme and scheme:lower()
    return scheme == "http" or scheme == "https"
  end
  api.probeable = probeable

  function api.load_times()
    local f = io.open(Config.HOME .. "/line_times.txt", "r")
    if f then
      local raw = f:read("*a") or ""; f:close()
      state.lineTimesDisk = raw
      for line in raw:gmatch("[^\r\n]+") do
        local ms, at, url = line:match("^(-?%d+)\t(%d+)\t(.+)$")
        if ms and at and url then state.lineTimes[url] = { ms = tonumber(ms), at = tonumber(at) } end
      end
    end
  end

  function api.save_times()
    local now = os.time()
    local lines = {}
    for url, lt in pairs(state.lineTimes or {}) do
      local ms = type(lt) == "table" and tonumber(lt.ms) or nil
      local at = type(lt) == "table" and tonumber(lt.at) or nil
      -- P8: drop entries past the same 7-day TTL that time_for enforces, so
      -- rotating-token URLs cannot grow line_times.txt without limit.
      if ms and at and now - at <= LINE_TTL then
        lines[#lines + 1] = string.format("%d\t%d\t%s", ms, at, url)
      else
        state.lineTimes[url] = nil
      end
    end
    table.sort(lines)
    local content = table.concat(lines, "\n") .. (#lines > 0 and "\n" or "")
    if content == state.lineTimesDisk then return end
    if Util.write_atomic(Config.HOME .. "/line_times.txt", content) then state.lineTimesDisk = content end
  end

  function api.time_for(url)
    local lt = url and state.lineTimes[url]
    if type(lt) ~= "table" then return nil end
    local at = tonumber(lt.at) or 0; local ms = tonumber(lt.ms)
    if not ms or os.time() - at > LINE_TTL then return nil end
    return lt
  end

  function api.time_text(url)
    local lt = api.time_for(url)
    if lt then
      local ms = tonumber(lt.ms) or 0
      -- UX-C: differentiate a real timeout (curl exit 28) from other failures.
      if ms == LINE_UNSUPPORTED then return "不支持测速" end
      if ms == LINE_FAILED then return "失败" end
      if ms < 0 then return "超时" end
      return string.format("%.1f 秒", ms / 1000)
    end
    -- Non-HTTP(S) lines are never probed: say so even before a check runs.
    if url and url ~= "" and url:match("^(%a[%w+.-]*)://") and not probeable(url) then return "不支持测速" end
    return ""
  end

  function api.fastest_line_index(row)
    local chs = env.get_channels()
    local best, bestms = nil, nil
    for i, ci in ipairs(row.lines or {}) do
      local ch = chs[ci]; local lt = api.time_for(ch and ch.url)
      local ms = lt and tonumber(lt.ms)
      -- Only healthy measurements can be the fastest line; -1/-2/-3 are sentinels.
      if ms and ms >= 0 then
        if not bestms or ms < bestms then best = i; bestms = ms end
      end
    end
    return best
  end

  -- UX-C: display order for the line picker once line-check data exists. Healthy
  -- lines come first (fastest first); failed/unsupported/unmeasured lines keep
  -- their original order behind them. The values stay original row.lines indices;
  -- row.lines itself is never reordered and the picker stores a display position.
  function api.line_order(row)
    local chs = env.get_channels()
    local n = #(row and row.lines or {})
    local order, msBy, any = {}, {}, false
    for i = 1, n do
      order[i] = i
      local ch = chs[row.lines[i]]
      local lt = api.time_for(ch and ch.url)
      local ms = lt and tonumber(lt.ms)
      if ms then
        any = true
        if ms >= 0 then msBy[i] = ms end
      end
    end
    if any and n > 1 then
      table.sort(order, function(a, b)
        local ma, mb = msBy[a], msBy[b]
        if ma and mb then if ma ~= mb then return ma < mb end
        elseif ma then return true
        elseif mb then return false end
        return a < b
      end)
    end
    return order
  end

  -- UX-C: line-picker host. Bracketed IPv6 literals must not be cut at their
  -- first ':' (the old pattern showed [2409 instead of [2409:...]:port).
  function api.url_host(url)
    local s = tostring(url or "")
    local rest = s:match("^%a[%w+.-]*://(.*)$")
    if not rest then return s end
    if rest:sub(1, 1) == "[" then
      local host = rest:match("^(%[[^%]]+%])")
      if host then
        local port = rest:match("^%[[^%]]+%]:(%d+)")
        return port and (host .. ":" .. port) or host
      end
    end
    return rest:match("^([^/:]+)") or s
  end

  -- Line check (测线): from the line picker press Y to probe every line of the
  -- current channel with curl (small range, 8 s max) and show the startup
  -- latency.  Results are persisted by URL and the fastest healthy line becomes
  -- the initial choice when no goodline is remembered.
  function api.start(p)
    if not p or not p.row then return end
    local row = p.row
    local lc = state.lineCheck
    if lc and lc.busy and lc.row == row then return end
    state.lineCheckSeq = state.lineCheckSeq + 1
    local seq = state.lineCheckSeq
    lc = { seq = seq, row = row, busy = true, done = 0, total = #(row.lines or {}) }
    state.lineCheck = lc
    log("line check: start " .. tostring(lc.total) .. " lines")
    if lc.total == 0 then lc.busy = false; return end
    local function record(i, url, ms)
      state.lineTimes[url] = { ms = ms, at = os.time() }
      api.save_times()
      lc.done = i
      local label = (ms >= 0 and (tostring(ms) .. " ms"))
        or (ms == LINE_TIMEOUT and "timeout")
        or (ms == LINE_UNSUPPORTED and "unsupported") or "failed"
      log("line check: line " .. tostring(i) .. "/" .. tostring(lc.total) .. " " .. label)
      if state.picker and state.picker.row == row then env.render() end
    end
    local function next_probe(i)
      if state.lineCheckSeq ~= seq or state.lineCheck ~= lc then return end
      if i > lc.total then
        lc.busy = false
        log("line check: done")
        if state.picker and state.picker.row == row then env.render() end
        return
      end
      local ci = row.lines[i]; local ch = env.get_channels()[ci]; local url = ch and ch.url or ""
      if url == "" then lc.done = i; next_probe(i + 1); return end
      if not probeable(url) then
        -- P5: curl cannot time rtmp/rtsp/udp/... lines; skip instead of failing.
        record(i, url, LINE_UNSUPPORTED)
        next_probe(i + 1)
        return
      end
      -- P5: probe with the same HTTP identity as playback (apply_http_options):
      -- channel UA, else Mozilla/5.0; channel Referer only when one is set.
      local ua = ch.ua or ""
      if ua == "" then ua = Config.DEFAULT_USER_AGENT end
      local ref = ch.ref or ""
      local args = { "curl", "-fsSL", "--connect-timeout", "4", "--max-time", "8", "--range", "0-65535", "-o", "/dev/null", "-w", "%{time_starttransfer}", "-A", ua }
      if ref ~= "" then args[#args + 1] = "-e"; args[#args + 1] = ref end
      args[#args + 1] = url
      Util.run_subprocess_async(args, function(ok, result, err, success, status)
        if state.lineCheckSeq ~= seq or state.lineCheck ~= lc then return end
        local out = tostring(result.stdout or "")
        local t = tonumber(out:match("([%d%.]+)"))
        local ms
        if ok and t then
          ms = math.floor(t * 1000 + 0.5)
        else
          -- UX-C: curl exit 28 is a timeout; refused/not-found/HTTP errors etc.
          -- are plain failures. error_string may carry a timeout wording.
          local st = tonumber(status) or tonumber(result.status) or -1
          local errs = tostring(result.error_string or err or ""):lower()
          if st == 28 or errs:find("timeout", 1, true) or errs:find("timed out", 1, true) then
            ms = LINE_TIMEOUT
          else
            ms = LINE_FAILED
          end
        end
        record(i, url, ms)
        next_probe(i + 1)
      end, log)
    end
    env.render()
    next_probe(1)
  end

  return api
end

return M
