import os
import sys

sys.setrecursionlimit(10000)
BITS = [1 << i for i in range(64)]


def maximal_masks(masks):
    """Drop empty, duplicate and dominated masks.

    If mask A is contained in mask B, some minimum cover using A can
    swap in B without growing, so A is never needed.
    """
    ordered = sorted(set(masks), key=int.bit_count, reverse=True)
    kept = []
    for mask in ordered:
        if not mask:
            continue
        for other in kept:
            if mask | other == other:
                break
        else:
            kept.append(mask)
    return kept


def permute_rarest(masks, target):
    """Renumber elements rarest-first.

    After this the least significant set bit of any uncovered set
    is a rarest uncovered element, so packing and branching find
    it with one bit operation instead of scanning rarity groups.
    """
    counts = [0] * 64
    for mask in masks:
        rest = mask & target
        while rest:
            low = rest & -rest
            counts[low.bit_length() - 1] += 1
            rest ^= low
    elements = []
    rest = target
    while rest:
        low = rest & -rest
        elements.append(low.bit_length() - 1)
        rest ^= low
    elements.sort(key=counts.__getitem__)
    rank = [0] * 64
    for new, old in enumerate(elements):
        rank[old] = new
    moved = []
    for mask in masks:
        rest = mask & target
        new_mask = 0
        while rest:
            low = rest & -rest
            new_mask |= BITS[rank[low.bit_length() - 1]]
            rest ^= low
        moved.append(new_mask)
    return moved, (1 << len(elements)) - 1


def build_index(masks, target):
    """Per-element covering masks, co-occurrence masks and rarity groups."""
    options = [[] for _ in range(64)]
    together = [0] * 64
    elements = []
    rest = target
    while rest:
        low = rest & -rest
        elements.append(low.bit_length() - 1)
        rest ^= low
    for mask in masks:
        rest = mask
        while rest:
            low = rest & -rest
            element = low.bit_length() - 1
            options[element].append(mask)
            together[element] |= mask
            rest ^= low
    by_count = {}
    for element in elements:
        covering = options[element]
        covering.sort(key=int.bit_count, reverse=True)
        by_count.setdefault(len(covering), 0)
        by_count[len(covering)] |= BITS[element]
    groups = [by_count[count] for count in sorted(by_count)]
    return options, together, groups


def packing_bound(uncovered, together, groups, limit):
    """Count elements no two of which share a mask.

    Each such element needs a different mask in any cover, so the
    count is a lower bound.  Stop as soon as it passes the limit.
    Elements are renumbered rarest-first, so the least significant
    bit is always a rarest remaining element.
    """
    count = 0
    rest = uncovered
    while rest:
        count += 1
        if count > limit:
            return count
        rest &= ~together[(rest & -rest).bit_length() - 1]
    return count


def capped_packing(uncovered, masks, options, groups, cap, limit):
    """Lower bound from elements each mask holds at most cap of.

    Greedily pick rarest uncovered elements while no mask reaches
    cap picked elements; once a mask does, its elements are blocked.
    Each cover mask can account for at most cap picked elements, so
    picked / cap rounded up bounds the cover size.  Cap 2 and 3 see
    structure the plain packing (cap 1) misses.
    """
    blocked = 0
    rest = uncovered
    picked = 0
    selected = 0
    while rest & ~blocked:
        available = rest & ~blocked
        element = (available & -available).bit_length() - 1
        picked += 1
        if picked > cap * limit:
            return limit + 1, selected | BITS[element]
        rest &= ~BITS[element]
        for mask in options[element]:
            if (mask & selected).bit_count() >= cap - 1:
                blocked |= mask
        selected |= BITS[element]
    return -(-picked // cap), selected


def greedy_cover(masks, target, options, groups, mode):
    """One deterministic greedy cover; mode picks the tie flavour."""
    uncovered = target
    chosen = []
    while uncovered:
        if mode == 2:
            element = (uncovered & -uncovered).bit_length() - 1
            pool = options[element]
        else:
            pool = masks
        best = 0
        best_key = -1
        for mask in pool:
            gain = (mask & uncovered).bit_count()
            if mode == 1:
                key = gain * gain * 64 - mask.bit_count()
            else:
                key = gain * 64 - mask.bit_count()
            if key > best_key:
                best_key = key
                best = mask
        chosen.append(best)
        uncovered &= ~best
    return chosen


def drop_redundant(chosen, target):
    """Remove chosen masks the others already make unnecessary."""
    index = 0
    while index < len(chosen):
        union = 0
        for other in chosen[:index] + chosen[index + 1:]:
            union |= other
        if union & target == target:
            chosen.pop(index)
        else:
            index += 1
    return len(chosen)


def make_search(masks, options, together, widest, failed):
    """Build the exact decision search as a closure over one instance.

    search(uncovered, room, need) decides whether room masks can
    cover uncovered.  Branching on the rarest uncovered element
    (the least significant bit, after renumbering) is complete:
    every cover uses one of the masks holding that element.
    """
    by_bit_options = {}
    by_bit_together = {}
    for element, covering in enumerate(options):
        if covering:
            by_bit_options[BITS[element]] = covering
            by_bit_together[BITS[element]] = together[element]

    def search(uncovered, room, need, options=by_bit_options,
               together=by_bit_together, failed=failed, widest=widest):
        if not uncovered:
            return True
        if room <= 0 or need > room * widest:
            return False
        if failed.get(uncovered, -1) >= room:
            return False
        rest = uncovered
        packed = 0
        while rest:
            packed += 1
            if packed > room:
                failed[uncovered] = room
                return False
            rest &= ~together[rest & -rest]
        gains = [mask & uncovered
                 for mask in options[uncovered & -uncovered]]
        tried = []
        for gain in gains:
            for other in tried:
                if gain | other == other:
                    break
            else:
                tried.append(gain)
                if search(uncovered ^ gain, room - 1,
                          need - gain.bit_count()):
                    return True
        failed[uncovered] = room
        return False

    return search


def split_components(target, together):
    """Split target into parts no mask crosses between."""
    parts = []
    rest = target
    while rest:
        seed = rest & -rest
        part = seed
        frontier = seed
        while frontier:
            low = frontier & -frontier
            frontier ^= low
            grown = together[low.bit_length() - 1] & rest & ~part
            part |= grown
            frontier |= grown
        parts.append(part)
        rest &= ~part
    return parts


def solve_target(target, raw_masks):
    """Exact minimum masks covering target, which is known coverable."""
    taken = 0
    raw_masks, target = permute_rarest(raw_masks, target)
    masks = maximal_masks(raw_masks)
    while True:
        options, together, groups = build_index(masks, target)
        forced = []
        seen = set()
        for covering in options:
            if len(covering) == 1 and covering[0] not in seen:
                seen.add(covering[0])
                forced.append(covering[0])
        if not forced:
            break
        taken += len(forced)
        for mask in forced:
            target &= ~mask
        if not target:
            return taken
        masks = maximal_masks([mask & target for mask in masks])
    parts = split_components(target, together)
    if len(parts) > 1:
        total = taken
        for part in parts:
            total += solve_target(part, masks)
        return total
    return taken + solve_connected(target, masks, options, together, groups)


def solve_connected(target, masks, options, together, groups):
    """Lower bound, greedy upper bound, then decision search upward.

    The first room the exact decision search accepts is optimal:
    every smaller room was either under a proven lower bound or
    exhausted by the complete branching above.
    """
    widest = max(mask.bit_count() for mask in masks)
    size = target.bit_count()
    lower = -(-size // widest)
    packed = packing_bound(target, together, groups, size)
    if packed > lower:
        lower = packed
    for cap in (2, 3, 4):
        packed, _selected = capped_packing(
            target, masks, options, groups, cap, size)
        if packed > lower:
            lower = packed
    upper = size + 1
    for mode in (0, 2):
        chosen = greedy_cover(masks, target, options, groups, mode)
        count = drop_redundant(chosen, target)
        if count < upper:
            upper = count
            if upper == lower:
                return upper
    failed = {}
    search = make_search(masks, options, together, widest, failed)
    for room in range(lower, upper):
        if search(target, room, size):
            return room
    return upper


def solve_batch(data):
    numbers = list(map(int, data.split()))
    if not numbers:
        return ""
    pos = 1
    answers = []
    bits = BITS
    for _ in range(numbers[0]):
        universe = numbers[pos]
        count = numbers[pos + 1]
        pos += 2
        masks = []
        union = 0
        for _ in range(count):
            size = numbers[pos]
            pos += 1
            mask = 0
            for _ in range(size):
                mask |= bits[numbers[pos]]
                pos += 1
            masks.append(mask)
            union |= mask
        full = (1 << universe) - 1
        if union != full:
            answers.append("-1")
        elif universe == 0:
            answers.append("0")
        else:
            answers.append(str(solve_target(full, masks)))
    return "\n".join(answers) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    names = []
    if os.path.isdir(in_dir):
        names = [name for name in os.listdir(in_dir)
                 if name.endswith(".in")]
    if not names:
        sys.stdout.write(solve_batch(sys.stdin.buffer.read()))
        return
    name = sorted(names)[0]
    with open(os.path.join(in_dir, name), "rb") as handle:
        result = solve_batch(handle.read())
    os.makedirs(out_dir, exist_ok=True)
    out_name = name[:-3] + ".out"
    with open(os.path.join(out_dir, out_name), "w") as handle:
        handle.write(result)


if __name__ == "__main__":
    main()
