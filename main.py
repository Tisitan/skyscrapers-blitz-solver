"""Skyscrapers. Each bit in a line domain represents one permutation."""

import os


def masks(n, left, right, cache={}):
    """Index all legal lines by position and zero-based height, once per file."""
    key = n, left, right
    if key in cache:
        return cache[key]

    last = n - 1
    if left < right:
        count, supports = masks(n, right, left)
        entry = count, supports[::-1]
    elif left > n or left + right > n + 1 or (last and left == right == 1):
        entry = 0, [[0] * n] * n
    elif not last:
        entry = 1, [[1]]
    elif right == 1 or left == 1:
        # Pin N at the end and remove it from the opposite sightline.
        count, shorter = masks(last, left - 1, 0)
        supports = [slot + [0] for slot in shorter]
        supports.append([0] * last + [(1 << count) - 1])
        entry = count, supports if right else supports[::-1]
    else:
        entry = insert_shortest(last, left, right)
    cache[key] = entry
    return entry


def insert_shortest(m, left, right):
    """Insert height 1 into length-m lines, increasing all old heights by one."""
    # Each insertion site gets a consecutive block of permutation bits.
    # Only insertion at a boundary can change a nonzero visibility count.
    start, front = masks(m, left and left - 1, right)
    width, inside = masks(m, left, right)
    end, back = masks(m, left, right and right - 1)
    offset = start + (m - 1) * width
    slots = [[0] * (m + 1) for _ in range(m + 1)]
    slots[0][0] = (1 << start) - 1
    slots[m][0] = ((1 << end) - 1) << offset
    block = ((1 << width) - 1) << start
    copies = 0
    for site in range(1, m):
        slots[site][0] = block
        block <<= width
        copies = (copies << width) | 1

    # Align the entire interior run before splitting it. Insertions at or
    # before i move the old height to i+1. Later insertions leave it at i.
    double = width * 2
    overlap = width * (m - 5)
    indices = range(m)
    for i in indices:
        prefix = (1 << (start + i * width)) - 1
        stay, move = slots[i], slots[i + 1]
        first, middle, final = front[i], inside[i], back[i]
        for h in indices:
            shifted = first[h]
            fixed = final[h] << offset
            bits = middle[h]
            if bits:
                if width <= 300:
                    bits *= copies
                else:
                    # Only lengths 7 and 8 have blocks this wide. Overlap
                    # two four-block runs to get five or six copies.
                    bits |= bits << width
                    bits |= bits << double
                    bits |= bits << overlap
                bits <<= start
                moved = bits & prefix
                shifted |= moved
                fixed |= bits ^ moved
            move[h + 1] = shifted
            stay[h + 1] |= fixed
    return offset + end, slots


# Each cell stores a byte-sized set of heights. Split on the tallest
# candidate, favoring both high buildings and small sets of choices.
HEIGHTS = [()]
for h in range(8):
    HEIGHTS += [subset + (h,) for subset in HEIGHTS]
for h in range(8):
    HEIGHTS[1 << h] = ()  # Both lines already enforce a singleton.
PRIORITY = [len(s) - s[-1] if s else 99 for s in HEIGHTS]


def search(live, cells, links, queue, heights=HEIGHTS, rank=PRIORITY.__getitem__):
    # Initially every line is queued. A branch starts with one line,
    # which is immediately removed before any neighbor can be enqueued.
    queued = [len(queue) > 1] * len(live)
    for line in queue:
        queued[line] = False
        candidates = live[line]
        for cell, neighbor, own, other in links[line]:
            for h in heights[cells[cell]]:
                if candidates & own[h]:
                    continue
                cells[cell] ^= 1 << h
                eliminated = live[neighbor] & other[h]
                if eliminated:
                    live[neighbor] ^= eliminated
                    if not live[neighbor]:
                        return None
                    if not queued[neighbor]:
                        queued[neighbor] = True
                        queue.append(neighbor)

    selected = min(cells, key=rank)
    values = heights[selected]
    if not values:
        return cells

    # Split just the column. The queue propagates the decision to the row.
    r, c = divmod(cells.index(selected), len(links) // 2)
    _, column, _, support = links[r][c]
    matching = live[column] & support[values[-1]]
    trial = live.copy()
    trial[column] = matching
    answer = search(trial, cells.copy(), links, [column])
    if answer is not None:
        return answer
    live[column] ^= matching
    return search(live, cells, links, [column])


def solve(n, clues):
    # Negative indices pick up the left side for rows. Columns start at top.
    lines = range(2 * n)
    tables = [masks(n, clues[i - n], clues[i + n]) for i in lines]
    sizes, support = zip(*tables)
    live = [(1 << size) - 1 for size in sizes]
    # Build both directions of each crossing in row-major order. This also
    # keeps each column's links ordered from top to bottom.
    links = [[] for _ in lines]
    cell = 0
    for r in range(n):
        row_links = links[r]
        for column, across in enumerate(support[r], n):
            down = support[column][r]
            row_links.append((cell, column, across, down))
            links[column].append((cell, r, down, across))
            cell += 1

    initial = [(1 << n) - 1] * (n * n)
    queue = sorted(lines, key=sizes.__getitem__)
    answer = search(live, initial, links, queue)
    digits = bytes(48 + value.bit_length() for value in answer)
    return b''.join(digits[k:k + n] + b'\n' for k in range(0, len(digits), n))


def main():
    source = os.getenv('MAKEFUN_INPUT_DIR', '/input')
    output = os.getenv('MAKEFUN_OUTPUT_DIR', '/output')
    filename, = os.listdir(source)
    with open(f'{source}/{filename}', 'rb') as puzzles:
        numbers = map(int, puzzles.read().split())
    with open(f'{output}/{filename[:-3]}.out', 'wb') as grids:
        for n in numbers:
            clues = [next(numbers) for _ in range(4 * n)]
            grids.write(solve(n, clues))


if __name__ == '__main__':
    main()
    # The output is closed. Leave the per-file tables to the OS.
    os._exit(0)
