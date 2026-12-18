-- app/library.lua — M3 UX data layer: favourites, recents, channel-row view model (one row per channel).
-- Pure Lua + injected {log, getCwd, sanitizeLine}; files: favorites.txt (one key/line), recents.txt (newest first, max 20).
local M = {}
local MAX_RECENTS = 20

function M.new(ctx)
    local log, getCwd, sanitizeLine = ctx.log, ctx.getCwd, ctx.sanitizeLine
    local favorites, favOrder = {}, {}
    local recents = {}
    local lib = {}

    local function cleanKey(k)
        if k == nil then return "" end
        local s = sanitizeLine(k):match("^%s*(.-)%s*$") or ""
        return s
    end
    local function favPath() return getCwd() .. "/favorites.txt" end
    local function recPath() return getCwd() .. "/recents.txt" end
    local function readLines(path)
        local f = io.open(path, "r")
        if not f then return {} end
        local content = f:read("*a") or ""
        f:close()
        local out = {}
        for line in content:gmatch("[^\r\n]+") do out[#out + 1] = line end
        return out
    end

    -- ===== favourites ===== --
    function lib.loadFavorites()
        favorites = {}; favOrder = {}
        for _, line in ipairs(readLines(favPath())) do
            local k = cleanKey(line)
            if k ~= "" and favorites[k] == nil then
                favorites[k] = true; favOrder[#favOrder + 1] = k
            end
        end
        return #favOrder
    end
    function lib.saveFavorites()
        local f = io.open(favPath(), "w")
        if not f then return false end
        for _, k in ipairs(favOrder) do
            if favorites[k] then f:write(sanitizeLine(k) .. "\n") end
        end
        f:close(); return true
    end
    function lib.isFavorite(key)
        local k = cleanKey(key); return k ~= "" and favorites[k] == true
    end
    function lib.favoriteCount() return #favOrder end
    function lib.favoriteKeys() local o = {}; for i, k in ipairs(favOrder) do o[i] = k end; return o end
    -- returns true if now favourite, false if removed, nil if invalid key
    function lib.toggleFavorite(key)
        local k = cleanKey(key)
        if k == "" then return nil end
        local now
        if favorites[k] then
            favorites[k] = nil; now = false
            for i, x in ipairs(favOrder) do if x == k then table.remove(favOrder, i); break end end
        else
            favorites[k] = true; favOrder[#favOrder + 1] = k; now = true
        end
        lib.saveFavorites()
        return now
    end

    -- ===== recents (newest first, unique keys, max 20) ===== --
    function lib.loadRecents()
        recents = {}; local seen = {}
        for _, line in ipairs(readLines(recPath())) do
            local k = cleanKey(line)
            if k ~= "" and not seen[k] then
                seen[k] = true; recents[#recents + 1] = k
                if #recents >= MAX_RECENTS then break end
            end
        end
        return #recents
    end
    function lib.saveRecents()
        local f = io.open(recPath(), "w")
        if not f then return false end
        for _, k in ipairs(recents) do f:write(sanitizeLine(k) .. "\n") end
        f:close(); return true
    end
    function lib.recents() local o = {}; for i, k in ipairs(recents) do o[i] = k end; return o end
    function lib.recentCount() return #recents end
    function lib.pushRecent(key)
        local k = cleanKey(key)
        if k == "" then return false end
        for i, x in ipairs(recents) do if x == k then table.remove(recents, i); break end end
        table.insert(recents, 1, k)
        while #recents > MAX_RECENTS do table.remove(recents) end
        lib.saveRecents()
        return true
    end
    function lib.clearRecents() recents = {}; lib.saveRecents() end
    function lib.clearFavorites() favorites = {}; favOrder = {}; lib.saveFavorites() end

    -- ===== row view model: collapse each contiguous run of lines (same key) into one row ===== --
    function lib.keyOf(ch) return cleanKey(ch and (ch.key or ch.name) or "") end
    function lib.buildRows(channels, perLine)
        local rows = {}
        if perLine then
            -- 每条线路一行 option: one row per source line, label keeps the old (n/N) suffix
            for i, c in ipairs(channels or {}) do
                local lt = c.lineTotal or 1
                local suffix = lt > 1 and (" (" .. tostring(c.lineNo or 1) .. "/" .. tostring(lt) .. ")") or ""
                rows[#rows + 1] = { key = lib.keyOf(c), name = (c.name or "") .. suffix, group = c.group or "未分组",
                    first = i, last = i, count = 1, lines = { i }, perLine = true, lineNo = c.lineNo, lineTotal = lt }
            end
            return rows
        end
        for i, c in ipairs(channels or {}) do
            local k = lib.keyOf(c)
            local last = rows[#rows]
            if last and last.key == k and last.last == i - 1 then
                last.last = i; last.count = last.count + 1; last.lines[#last.lines + 1] = i
            else
                rows[#rows + 1] = {
                    key = k, name = c.name or k, group = c.group or "未分组",
                    first = i, last = i, count = 1, lines = { i },
                }
            end
        end
        return rows
    end
    -- group tabs in source order: ★收藏 / 最近 / first-seen groups (virtual tabs are ids, not group names)
    function lib.tabs(rows)
        local tabs = { { id = "fav", label = "♦收藏", virtual = true }, { id = "recent", label = "最近", virtual = true } }
        local seen = {}
        for _, r in ipairs(rows or {}) do
            local g = r.group or "未分组"
            if not seen[g] then seen[g] = true; tabs[#tabs + 1] = { id = g, label = g, group = g } end
        end
        return tabs
    end
    -- filter rows for a tab; virtual favourites keep row order, recents follow newest-first key order
    function lib.filterRows(rows, tabId)
        local out = {}
        if tabId == "fav" then
            for _, r in ipairs(rows or {}) do if favorites[r.key] then out[#out + 1] = r end end
        elseif tabId == "recent" then
            local byKey = {}
            for _, r in ipairs(rows or {}) do if byKey[r.key] == nil then byKey[r.key] = r end end
            for _, k in ipairs(recents) do if byKey[k] then out[#out + 1] = byKey[k] end end
        else
            for _, r in ipairs(rows or {}) do if r.group == tabId then out[#out + 1] = r end end
        end
        return out
    end
    -- row containing original channel index; returns row, rowIndex
    function lib.rowAtChannel(rows, channelIndex)
        for ri, r in ipairs(rows or {}) do
            if channelIndex >= r.first and channelIndex <= r.last then return r, ri end
        end
        return nil, nil
    end
    -- A on a one-row channel: remembered good URL if it belongs to this row, else the run's first line
    function lib.chooseLine(row, channels, goodline)
        if not row then return nil end
        if row.perLine then return row.first end
        local goodURL = goodline and goodline.lines and goodline.lines[row.key]
        if goodURL and channels then
            for _, i in ipairs(row.lines) do
                if channels[i] and channels[i].url == goodURL then return i end
            end
        end
        return row.first
    end

    return lib
end

return M
