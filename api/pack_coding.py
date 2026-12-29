"""Course pack for the sample self-study course: coding interview patterns.

Same shape as the statistics pack in packs.py. Written for this project.
The practice links point to related public LeetCode problems by URL only;
none of their problem text or solutions is copied here.
"""


def _lc(slug: str, title: str) -> dict:
    return {"title": title, "url": f"https://leetcode.com/problems/{slug}/", "site": "LeetCode"}


CODING_PATTERNS = {
    "key": "coding-patterns",
    "subject": "Computer science",
    "unit": "Coding interview patterns",
    "groups": ["Foundations", "Arrays and strings", "Searching", "Graphs and DP"],
    "concepts": [
        {
            "key": "big-o",
            "name": "Big-O complexity",
            "group": 0,
            "prereqs": [],
            "aliases": ["big-o", "big o", "time complexity", "space complexity"],
            "summary": "How an algorithm's running time or memory grows as the input size n grows, ignoring constants: O(n) grows in step with n, O(n^2) with its square.",
            "questions": [
                ("define", "Define it in your own words", "What does it actually mean when someone says an algorithm is O(n)?"),
                ("distinguish", "Tell it apart from exact speed", "So O(n) means it takes exactly n milliseconds, right?"),
                ("apply", "Use it on real code", "Can you show me how you'd figure out the Big-O of a loop inside another loop?"),
                ("whatif", "What doubling the input does", "If I double the input size, what happens to an O(n^2) algorithm's running time, and why?"),
                ("transfer", "Why interviewers care", "Why do interviewers keep asking for the complexity if the code already works?"),
            ],
            "comprehension": [["grow", "grows", "scales", "increase"], ["input size", "size of the input", " n ", "n grows", "number of elements"], ["ignore constant", "drop constant", "worst case", "upper bound", "roughly", "order of"]],
            "application": ["loop", "nested", "for each", "array", "list", "o(n", "o(1", "o(log"],
            "reasoning": {"right": ["four times", "4x", "quadruple", "square", "4 times"], "wrong": ["twice as slow", "twice as long", "2x slower", "two times slower", "stays the same"]},
            "misconceptions": [
                {"key": "bigo-exact-time", "label": "Big-O is the exact running time", "patterns": [r"\bexactly\b.{0,30}(seconds|milliseconds|ms|steps)", r"\b(yes|yeah|right)\b.{0,30}(milliseconds|seconds)"], "probe": "So an O(n) loop over 10 items always takes exactly 10 milliseconds?"},
            ],
            "links": [],
        },
        {
            "key": "hash-maps",
            "name": "Hash maps",
            "group": 1,
            "prereqs": ["big-o"],
            "aliases": ["hash map", "hash maps", "hashmap", "hash table", "dictionary", "hash set"],
            "summary": "A structure that stores key-value pairs and finds a key in O(1) time on average, by hashing the key to a slot, so you can trade memory for speed.",
            "questions": [
                ("define", "Define it in your own words", "What is a hash map, and why is looking something up in it so fast?"),
                ("distinguish", "Tell it apart from searching a list", "Isn't checking a hash map basically the same as looping through a list until I find it?"),
                ("apply", "Use it on a real problem", "Can you walk me through using a hash map to find two numbers in a list that add up to a target?"),
                ("whatif", "What collisions change", "What happens to lookup time if lots of keys land in the same slot, and why?"),
                ("transfer", "Where else it shows up", "Where else would a hash map show up, outside of interview problems?"),
            ],
            "comprehension": [["key", "keys"], ["value", "values", "pair"], ["o(1)", "constant time", "instant", "average", "hash function", "hashing"]],
            "application": ["target", "complement", "seen", "count", "frequency", "store", "already", "two sum"],
            "reasoning": {"right": ["slower", "o(n)", "linear", "worse", "longer", "degrade"], "wrong": ["still o(1)", "stays the same", "doesn't change", "no effect"]},
            "misconceptions": [
                {"key": "hash-always-o1", "label": "Hash map lookups are always O(1), even with collisions", "patterns": [r"\balways\b.{0,20}o\(1\)", r"(collisions?|same slot).{0,40}(doesn't|does not|won't) (matter|change|affect)"], "probe": "So even if every key landed in the same slot, it would still be instant?"},
            ],
            "links": [_lc("two-sum", "Two Sum"), _lc("valid-anagram", "Valid Anagram"), _lc("group-anagrams", "Group Anagrams"), _lc("contains-duplicate", "Contains Duplicate")],
        },
        {
            "key": "two-pointers",
            "name": "Two pointers",
            "group": 1,
            "prereqs": ["big-o"],
            "aliases": ["two pointers", "two-pointer", "two pointer", "left and right pointer"],
            "summary": "Walking two indexes through a sequence, often from both ends toward the middle, moving one based on a comparison so the whole scan takes O(n) instead of checking every pair.",
            "questions": [
                ("define", "Define it in your own words", "What's the two pointers pattern? Like, what are the two pointers pointing at?"),
                ("distinguish", "Tell it apart from checking every pair", "Isn't two pointers just a fancy way of trying every pair of numbers?"),
                ("apply", "Use it on a real problem", "Can you walk me through checking if a word is a palindrome with two pointers?"),
                ("whatif", "What an unsorted array changes", "If the array isn't sorted, does moving the left or right pointer still work for finding a pair with a target sum? Why?"),
                ("transfer", "Where else it shows up", "Where else does the two-pointer idea show up besides arrays in interviews?"),
            ],
            "comprehension": [["two index", "two indices", "two indexes", "left", "start"], ["right", "end", "both ends", "toward the middle", "move"], ["o(n)", "one pass", "single pass", "linear", "instead of every pair"]],
            "application": ["palindrome", "compare", "left", "right", "sorted", "pair", "move", "skip"],
            "reasoning": {"right": ["sorted", "doesn't work", "won't work", "breaks", "need to sort", "can't tell which", "no longer"], "wrong": ["still works", "works the same", "doesn't matter"]},
            "misconceptions": [
                {"key": "two-pointers-any-order", "label": "Two pointers works on any array, sorted or not", "patterns": [r"(doesn't|does not) (need|have) to be sorted", r"(sorted|order).{0,20}(doesn't|does not) matter", r"\bstill works\b"], "probe": "So I could use left and right pointers to find a target sum in a shuffled array too?"},
            ],
            "links": [_lc("valid-palindrome", "Valid Palindrome"), _lc("container-with-most-water", "Container With Most Water"), _lc("3sum", "3Sum")],
        },
        {
            "key": "sliding-window",
            "name": "Sliding window",
            "group": 1,
            "prereqs": ["two-pointers", "hash-maps"],
            "aliases": ["sliding window", "window"],
            "summary": "Keeping a contiguous range of a sequence and updating its result as one end grows and the other shrinks, so you never recompute the whole range from scratch.",
            "questions": [
                ("define", "Define it in your own words", "What's a sliding window? What exactly is sliding?"),
                ("distinguish", "Tell it apart from two pointers", "Isn't a sliding window just two pointers? What's actually different?"),
                ("apply", "Use it on a real problem", "Can you walk me through finding the longest stretch of a string with no repeated letters?"),
                ("whatif", "What happens when the window breaks a rule", "When the window stops being valid, why do we move the left side instead of starting over?"),
                ("transfer", "Where else it shows up", "Where else would a sliding window be useful, outside of strings and arrays?"),
            ],
            "comprehension": [["contiguous", "range", "substring", "subarray", "window"], ["grow", "expand", "extend", "add the next"], ["shrink", "move the left", "drop", "remove from the left", "slide"]],
            "application": ["longest", "substring", "repeat", "set", "count", "left", "right", "max"],
            "reasoning": {"right": ["already", "reuse", "don't recompute", "without recomputing", "o(n)", "each element once", "keep the rest"], "wrong": ["start over", "recompute", "from scratch"]},
            "misconceptions": [
                {"key": "window-recompute", "label": "You recompute the whole window every step", "patterns": [r"recomput\w* (the )?(whole|entire) window", r"start over (each|every) time"], "probe": "So every time it slides, we add up everything inside it again?"},
            ],
            "links": [_lc("longest-substring-without-repeating-characters", "Longest Substring Without Repeating Characters"), _lc("best-time-to-buy-and-sell-stock", "Best Time to Buy and Sell Stock"), _lc("minimum-window-substring", "Minimum Window Substring")],
        },
        {
            "key": "binary-search",
            "name": "Binary search",
            "group": 2,
            "prereqs": ["big-o"],
            "aliases": ["binary search"],
            "summary": "Finding a target in sorted data by checking the middle and throwing away the half that can't contain it, which takes O(log n) steps.",
            "questions": [
                ("define", "Define it in your own words", "How does binary search work, step by step?"),
                ("distinguish", "Tell it apart from a linear scan", "If binary search is so fast, why not use it on any list?"),
                ("apply", "Use it on a real problem", "Can you show me binary search on something that isn't a list of numbers?"),
                ("whatif", "What doubling the data does", "If the sorted list doubles in size, how many more steps does binary search need? Why?"),
                ("transfer", "Where else it shows up", "Where else does the halving idea show up besides searching arrays?"),
            ],
            "comprehension": [["sorted", "in order"], ["middle", "midpoint", "half"], ["discard", "throw away", "eliminate", "ignore", "cut", "log"]],
            "application": ["middle", "half", "dictionary", "page", "version", "guess", "lower", "higher"],
            "reasoning": {"right": ["one more", "one extra", "1 more", "just one", "log"], "wrong": ["twice as many", "double the steps", "2x the steps", "two times as many"]},
            "misconceptions": [
                {"key": "binary-unsorted", "label": "Binary search works on unsorted data", "patterns": [r"(unsorted|any list|any array).{0,30}(works|fine|ok)", r"(doesn't|does not) (need|have) to be sorted"], "probe": "So I could binary search a shuffled list of names too?"},
            ],
            "links": [_lc("binary-search", "Binary Search"), _lc("search-in-rotated-sorted-array", "Search in Rotated Sorted Array"), _lc("first-bad-version", "First Bad Version")],
        },
        {
            "key": "graph-traversal",
            "name": "BFS and DFS",
            "group": 3,
            "prereqs": ["hash-maps"],
            "aliases": ["bfs", "dfs", "breadth-first", "depth-first", "graph traversal", "breadth first", "depth first"],
            "summary": "Two ways to visit every node of a graph or tree: breadth-first search explores level by level with a queue, depth-first search goes as deep as possible first with a stack or recursion.",
            "questions": [
                ("define", "Define it in your own words", "What's the difference between BFS and DFS, in plain words?"),
                ("distinguish", "Tell them apart: which finds the shortest path", "Do BFS and DFS both find the shortest path in a maze?"),
                ("apply", "Use it on a real problem", "Can you walk me through counting islands on a grid map?"),
                ("whatif", "What forgetting 'visited' does", "What happens if we don't keep track of the nodes we've already visited? Why?"),
                ("transfer", "Where else it shows up", "Where else would BFS or DFS show up outside of coding interviews?"),
            ],
            "comprehension": [["breadth", "level by level", "layer", "queue", "neighbors first"], ["depth", "as deep as", "stack", "recursion", "backtrack"], ["visit", "every node", "graph", "tree"]],
            "application": ["island", "grid", "visited", "neighbor", "queue", "stack", "maze", "friends"],
            "reasoning": {"right": ["loop forever", "infinite", "cycle", "revisit", "again and again", "never ends"], "wrong": ["nothing", "same result", "doesn't matter", "faster"]},
            "misconceptions": [
                {"key": "dfs-shortest", "label": "DFS finds the shortest path in an unweighted graph", "patterns": [r"\b(both|dfs)\b.{0,30}shortest", r"\b(yes|yeah)\b.{0,20}both"], "probe": "So depth-first would also give me the fewest steps out of a maze?"},
            ],
            "links": [_lc("number-of-islands", "Number of Islands"), _lc("binary-tree-level-order-traversal", "Binary Tree Level Order Traversal"), _lc("clone-graph", "Clone Graph")],
        },
        {
            "key": "dynamic-programming",
            "name": "Dynamic programming",
            "group": 3,
            "prereqs": ["big-o", "graph-traversal"],
            "aliases": ["dynamic programming", "memoization", "memoisation", "tabulation", " dp "],
            "summary": "Solving a problem by breaking it into overlapping subproblems, solving each once and storing the answer (memoization or a table), so repeated work disappears.",
            "questions": [
                ("define", "Define it in your own words", "What is dynamic programming? It sounds scarier than it probably is."),
                ("distinguish", "Tell it apart from plain recursion", "Isn't dynamic programming just recursion with a fancy name?"),
                ("apply", "Use it on a real problem", "Can you walk me through counting the ways to climb stairs taking 1 or 2 steps at a time?"),
                ("whatif", "What storing answers changes", "What happens to the running time of the stairs problem when we remember answers we've already computed? Why?"),
                ("transfer", "Where else it shows up", "Where else does dynamic programming show up outside interviews?"),
            ],
            "comprehension": [["subproblem", "smaller problem", "break it down", "smaller version"], ["overlap", "repeat", "same subproblem", "again"], ["store", "memo", "cache", "table", "remember", "save"]],
            "application": ["stairs", "ways", "f(n", "n-1", "n-2", "table", "coin", "path"],
            "reasoning": {"right": ["linear", "o(n)", "much faster", "once each", "only once", "exponential to", "no longer exponential"], "wrong": ["still exponential", "doesn't change", "no difference", "stays the same"]},
            "misconceptions": [
                {"key": "dp-is-recursion", "label": "Dynamic programming is just recursion", "patterns": [r"\b(yes|yeah|right)\b.{0,30}(just|only) recursion", r"\bjust recursion\b"], "probe": "So any recursive function is dynamic programming?"},
            ],
            "links": [_lc("climbing-stairs", "Climbing Stairs"), _lc("house-robber", "House Robber"), _lc("coin-change", "Coin Change")],
        },
    ],
}


NOTES_TITLE = "Sample · Coding interview patterns, notes.txt"

NOTES_PAGES = [
    """Coding interview patterns
Most interview problems are variations on a few patterns. Learn the pattern, and you can recognize it in a problem you've never seen.
For each problem: say the brute force, name the pattern, explain why it's faster, and state the time and space complexity.""",
    """Big-O complexity
Big-O describes how running time or memory grows as the input size n grows, ignoring constants and smaller terms.
A single loop over n items is O(n). A loop inside a loop over the same items is O(n^2): doubling n makes it about four times slower.
Big-O is not the exact running time. Two O(n) programs can differ in speed; Big-O tells you how each one scales.""",
    """Hash maps
A hash map stores key-value pairs. A hash function turns each key into a slot, so finding a key takes O(1) time on average.
Classic use: to find two numbers that add up to a target, store each number you've seen; for each new number, check whether its complement is already in the map. One pass, O(n) time, O(n) extra memory.
When many keys collide in the same slot, lookups slow down toward O(n). Good hash functions keep collisions rare.""",
    """Two pointers
Two pointers walk two indexes through a sequence, often one from each end toward the middle, moving one of them based on a comparison.
Checking a palindrome: compare the left and right characters, move both inward, stop at the middle. O(n) time, O(1) space.
For a pair with a target sum, the array must be sorted: if the sum is too small, move the left pointer right; too big, move the right pointer left. Without sorting, you can't tell which pointer to move.""",
    """Sliding window
A sliding window keeps a contiguous range of an array or string. Grow the right edge to add elements; when the window breaks a rule, shrink it from the left.
Longest substring with no repeated characters: keep the window's letters in a set; when the new letter is already inside, drop letters from the left until it isn't.
You never recompute the whole window: each element enters and leaves once, so the scan is O(n).""",
    """Binary search
Binary search finds a target in sorted data: check the middle, then discard the half that can't contain the target.
Each step halves what's left, so it takes O(log n) steps. Doubling the data adds just one more step.
It needs sorted data, or any yes/no question that flips once, like finding the first bad version of a program.""",
    """BFS and DFS
Breadth-first search (BFS) visits a graph level by level using a queue. In an unweighted graph it finds the shortest path, the fewest edges.
Depth-first search (DFS) goes as deep as possible before backtracking, using a stack or recursion. It's good for exploring everything, like counting islands on a grid.
Always mark nodes as visited. Without it, a cycle makes the search revisit nodes forever.""",
    """Dynamic programming
Dynamic programming solves a problem by breaking it into overlapping subproblems and storing each answer so it's computed once.
Climbing stairs with steps of 1 or 2: ways(n) = ways(n-1) + ways(n-2). Plain recursion recomputes the same values and takes exponential time; storing them (memoization, or filling a table from the bottom up) makes it O(n).
Recursion alone isn't dynamic programming: the key is reusing answers to repeated subproblems.""",
]


PRACTICE_TITLE = "Sample · Coding interview practice set.txt"

# Original practice problems in the past-exam format, so they're split into
# questions, linked to concepts and used first in quizzes.
PRACTICE_TEXT = """Coding interview practice set
1 Multiple Choice
Pick the best answer.
1. Which Big-O best describes a loop over n items with another loop over the same n items inside it?
A. O(n)
B. O(n log n)
C. O(n^2)
2. You need to know whether a word has been seen before, for each of n words. Which structure makes each check fastest on average?
A. A sorted list with binary search
B. A hash map (or hash set)
C. An unsorted list
3. Binary search on a sorted list of 1,000,000 names needs about how many steps?
A. About 20
B. About 1,000
C. About 500,000
4. Which search finds the fewest moves out of a maze where every move costs the same?
A. Depth-first search
B. Breadth-first search
C. Either one, always
\f2 Talk it through
Explain your approach out loud, as in an interview: the idea, then the time and space complexity.
1. Using two pointers, how would you check whether a sentence reads the same forwards and backwards, ignoring spaces?
2. A delivery app logs the minutes each order took. Using a sliding window, how would you find the busiest 60-minute stretch of the day?
3. With dynamic programming, how would you count the ways to make 12 dollars from 1, 2 and 5 dollar bills?
4. You have a hash map of usernames. Why can lookups get slower as it fills up, and what keeps them fast?
Answer key
1. C
2. B
3. A
4. B
"""
