-- SPDX-License-Identifier: GPL-3.0-or-later
-- app/library.lua — M3 UX data layer: favourites, recents, channel-row view model.
-- Channel mode: one row per (group, channel key) pair; each row carries every line of
-- that channel across groups for failover. Per-line mode: one row per source line.
-- Pure Lua + injected {log, getCwd, sanitizeLine}; files: favorites.txt (one key/line), recents.txt (newest first, max 20).
local M = {}
local MAX_RECENTS = 20

function M.new(ctx)
    local log, getCwd, sanitizeLine = ctx.log, ctx.getCwd, ctx.sanitizeLine
    local favorites, favOrder = {}, {}
    local recents = {}
    -- N13: true when the last save failed, so a later unchanged-looking push/clear retries the write.
    local favoritesDirty, recentsDirty = false, false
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
    -- F10: write via a temp file in the same directory and rename over the target,
    -- so a power loss can never leave a half-written favourites/recents file.
    -- On Windows os.rename cannot replace an existing file, hence remove+rename.
    -- N7: flush the temp file to the card before the rename (exfat has no journal).
    -- LuaJIT FFI; silently a no-op when ffi/fsync is unavailable (e.g. Windows).
    local function fsyncFile(path)
        local ok, ffi = pcall(require, "ffi")
        if not ok or not ffi then return false end
        pcall(ffi.cdef, "int open(const char *pathname, int flags, ...); int fsync(int fd); int close(int fd);")
        local okAll, synced = pcall(function()
            local fd = ffi.C.open(path, 0) -- O_RDONLY
            if fd == nil or fd < 0 then return false end
            local okSync = pcall(function() return ffi.C.fsync(fd) end)
            pcall(function() return ffi.C.close(fd) end)
            return okSync
        end)
        return okAll and synced == true
    end
    local function writeFileAtomic(path, writeBody)
        local tmp = path .. ".tmp"
        local f = io.open(tmp, "w")
        if not f then return false end
        local ok = pcall(writeBody, f)
        local closed = f:close()
        if not ok or closed == nil then os.remove(tmp); return false end
        fsyncFile(tmp) -- N7: data must reach the card before the rename
        if os.rename(tmp, path) then return true end
        if package.config:sub(1, 1) == "\\" then
            os.remove(path)
            if os.rename(tmp, path) then return true end
        end
        os.remove(tmp)
        return false
    end

    -- ===== favourites ===== --
    function lib.loadFavorites()
        favorites = {}; favOrder = {}
        favoritesDirty = false
        for _, line in ipairs(readLines(favPath())) do
            local k = cleanKey(line)
            if k ~= "" and favorites[k] == nil then
                favorites[k] = true; favOrder[#favOrder + 1] = k
            end
        end
        return #favOrder
    end
    function lib.saveFavorites()
        local ok = writeFileAtomic(favPath(), function(f)
            for _, k in ipairs(favOrder) do
                if favorites[k] then f:write(sanitizeLine(k) .. "\n") end
            end
        end)
        favoritesDirty = not ok
        return ok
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
        recentsDirty = false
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
        local ok = writeFileAtomic(recPath(), function(f)
            for _, k in ipairs(recents) do f:write(sanitizeLine(k) .. "\n") end
        end)
        recentsDirty = not ok
        return ok
    end
    function lib.recents() local o = {}; for i, k in ipairs(recents) do o[i] = k end; return o end
    function lib.recentCount() return #recents end
    function lib.pushRecent(key)
        local k = cleanKey(key)
        if k == "" then return false end
        -- N13: replaying the channel that is already the newest recent changes nothing,
        -- so don't rewrite recents.txt on every channel change.
        if recents[1] == k and not recentsDirty then return true end
        for i, x in ipairs(recents) do if x == k then table.remove(recents, i); break end end
        table.insert(recents, 1, k)
        while #recents > MAX_RECENTS do table.remove(recents) end
        lib.saveRecents()
        return true
    end
    function lib.clearRecents()
        if #recents == 0 and not recentsDirty then return end -- N13: nothing to write
        recents = {}; lib.saveRecents()
    end
    function lib.clearFavorites()
        if #favOrder == 0 and not favoritesDirty then return end -- N13: nothing to write
        favorites = {}; favOrder = {}; lib.saveFavorites()
    end

    -- ===== row view model ===== --
    -- Channel rows: one row per (group, channel key) pair, in first-seen pair order.
    -- A channel listed in two groups appears once under each group; both rows carry
    -- all lines of that key (across groups) for failover. row.key is the channel
    -- identity (favourites/recents/goodlines) and is NOT unique per row when the
    -- channel spans groups: use row.id or (row.group, row.key) for row identity.
    -- row.ownLines are the lines physically listed in this row's own group.
    function lib.keyOf(ch) return cleanKey(ch and (ch.key or ch.name) or "") end
    function lib.rowId(row)
        if not row then return nil end
        if row.id ~= nil then return row.id end
        local id = tostring(row.group or "未分组") .. "\0" .. tostring(row.key or "")
        if row.perLine then id = id .. "\0" .. tostring(row.first or "") end
        return id
    end
    function lib.buildRows(channels, perLine)
        local rows = {}
        if perLine then
            -- 每条线路一行 option: one row per source line, label keeps the old (n/N) suffix
            for i, c in ipairs(channels or {}) do
                local lt = c.lineTotal or 1
                local suffix = lt > 1 and (" (" .. tostring(c.lineNo or 1) .. "/" .. tostring(lt) .. ")") or ""
                local key = lib.keyOf(c)
                local group = c.group or "未分组"
                rows[#rows + 1] = { id = tostring(group) .. "\0" .. key .. "\0" .. tostring(i),
                    key = key, name = (c.name or "") .. suffix, group = group,
                    first = i, last = i, count = 1, lines = { i }, ownLines = { i },
                    perLine = true, lineNo = c.lineNo, lineTotal = lt }
            end
            return rows
        end
        -- N2/F17: one row per (group, channel key) pair, in first-seen pair order.
        -- Every line with the same key belongs to each of that channel's rows, even
        -- when lines are non-adjacent or come from another group, so failover can use
        -- all of them. first = first line index, last = last (highest) line index,
        -- count = #lines; first..last is NOT a contiguous range, so lookups must use
        -- row.lines; row.ownLines holds the lines listed under this row's own group.
        local allLinesByKey = {}
        for i, c in ipairs(channels or {}) do
            local k = lib.keyOf(c)
            local list = allLinesByKey[k]
            if not list then list = {}; allLinesByKey[k] = list end
            list[#list + 1] = i
        end
        local byPair = {}
        for i, c in ipairs(channels or {}) do
            local k = lib.keyOf(c)
            local g = c.group or "未分组"
            local pair = tostring(g) .. "\0" .. k
            local row = byPair[pair]
            if row then
                row.ownLines[#row.ownLines + 1] = i
            else
                local all = allLinesByKey[k] or { i }
                local lines = {}
                for j, ci in ipairs(all) do lines[j] = ci end
                row = {
                    id = pair, key = k, name = c.name or k, group = g,
                    first = lines[1], last = lines[#lines], count = #lines,
                    lines = lines, ownLines = { i },
                }
                byPair[pair] = row
                rows[#rows + 1] = row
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
    -- N9: distinct channel count per group (streams are not channels). Accepts
    -- channel rows (either mode) or raw channels: entries are identified by
    -- (group, key), so duplicate lines and duplicate group rows count once. Feed it
    -- the rows the tab picker lists (allRows after hidden-group filtering).
    function lib.groupCounts(rows)
        local counts, seen = {}, {}
        for _, r in ipairs(rows or {}) do
            local g = r.group or "未分组"
            local k = r.key
            if k == nil then k = r.name or "" end
            local id = tostring(g) .. "\0" .. tostring(k)
            if not seen[id] then seen[id] = true; counts[g] = (counts[g] or 0) + 1 end
        end
        return counts
    end
    -- filter rows for a tab; virtual favourites keep row order, recents follow newest-first key order
    function lib.filterRows(rows, tabId)
        local out = {}
        if tabId == "fav" then
            -- favourites are keyed by channel: a channel listed in two groups appears
            -- once in ♦收藏 (its first-seen row) while staying in both group tabs.
            local seen = {}
            for _, r in ipairs(rows or {}) do
                if favorites[r.key] and not seen[r.key] then seen[r.key] = true; out[#out + 1] = r end
            end
        elseif tabId == "recent" then
            local byKey = {}
            for _, r in ipairs(rows or {}) do if byKey[r.key] == nil then byKey[r.key] = r end end
            for _, k in ipairs(recents) do if byKey[k] then out[#out + 1] = byKey[k] end end
        else
            for _, r in ipairs(rows or {}) do if r.group == tabId then out[#out + 1] = r end end
        end
        return out
    end
    function lib.rowAtChannel(rows, channelIndex, group)
        if group ~= nil then
            -- the requested group's row that physically owns this channel index
            for ri, r in ipairs(rows or {}) do
                if (r.group or "未分组") == group then
                    for _, ci in ipairs(r.ownLines or r.lines or {}) do
                        if ci == channelIndex then return r, ri end
                    end
                end
            end
            -- the requested group's row carries this index as a failover line
            for ri, r in ipairs(rows or {}) do
                if (r.group or "未分组") == group then
                    for _, ci in ipairs(r.lines or {}) do
                        if ci == channelIndex then return r, ri end
                    end
                end
            end
        end
        for ri, r in ipairs(rows or {}) do
            -- F17: rows may be non-contiguous, so test the actual line indices.
            for _, ci in ipairs(r.ownLines or r.lines or {}) do
                if ci == channelIndex then return r, ri end
            end
        end
        if group ~= nil then
            for ri, r in ipairs(rows or {}) do
                for _, ci in ipairs(r.lines or {}) do
                    if ci == channelIndex then return r, ri end
                end
            end
        end
        return nil, nil
    end
    -- F16: per-line mode shows one row per source line, but playback still needs all
    -- lines of the channel for failover. Given one per-line row and the full row list,
    -- return a merged logical row for every row with the same key (first-seen line
    -- order); the list itself keeps its one-row-per-line view. Non-per-line rows are
    -- already logical and are returned unchanged. nil row -> nil.
    function lib.logicalRow(rows, row)
        if not row then return nil end
        if not row.perLine then return row end
        local key = row.key
        local lines, seen = {}, {}
        local firstRow
        for _, r in ipairs(rows or {}) do
            if r.key == key then
                if not firstRow then firstRow = r end
                for _, ci in ipairs(r.lines or {}) do
                    if not seen[ci] then seen[ci] = true; lines[#lines + 1] = ci end
                end
            end
        end
        if #lines == 0 then lines[1] = row.first; firstRow = row end
        local base = (firstRow.name or firstRow.key or "")
        if (firstRow.lineTotal or 1) > 1 then
            base = base:gsub(" %(%d+/%d+%)$", "")
        end
        return {
            key = key, name = base, group = firstRow.group or "未分组",
            first = lines[1], last = lines[#lines], count = #lines, lines = lines,
            lineNo = row.lineNo, lineTotal = row.lineTotal or #lines,
            perLine = false, logical = true,
        }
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
