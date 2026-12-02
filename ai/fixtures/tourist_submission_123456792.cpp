// Submission 123456792 - WRONG_ANSWER on Problem D (Segment Tree Beats)
// Contest 1890, Problem D - Rating 2400
// Tags: data structures, segment tree
// Failure Pattern: Off-by-one in lazy propagation push

#include <bits/stdc++.h>
using namespace std;

struct Node {
    long long max1, max2, cnt_max;
    long long sum;
    long long lazy;
    Node(): max1(0), max2(-1), cnt_max(0), sum(0), lazy(0) {}
};

class SegmentTreeBeats {
    vector<Node> tree;
    int n;
    
    Node merge(const Node& a, const Node& b) {
        Node res;
        res.sum = a.sum + b.sum;
        if (a.max1 > b.max1) {
            res.max1 = a.max1;
            res.cnt_max = a.cnt_max;
            res.max2 = max(a.max2, b.max1);
        } else if (a.max1 < b.max1) {
            res.max1 = b.max1;
            res.cnt_max = b.cnt_max;
            res.max2 = max(a.max1, b.max2);
        } else {
            res.max1 = a.max1;
            res.cnt_max = a.cnt_max + b.cnt_max;
            res.max2 = max(a.max2, b.max2);
        }
        return res;
    }
    
    void apply_max(int v, long long x) {
        if (tree[v].max1 <= x) return;
        tree[v].sum -= (tree[v].max1 - x) * tree[v].cnt_max;
        tree[v].max1 = x;
        tree[v].lazy = max(tree[v].lazy, x);
    }
    
    void push(int v) {
        // BUG: Off-by-one - should check both children
        // Missing: apply_max to right child in some cases
        apply_max(v << 1, tree[v].lazy);
        apply_max(v << 1 | 1, tree[v].lazy);
        tree[v].lazy = 0;
    }
    
    void build(int v, int tl, int tr, const vector<int>& a) {
        if (tl == tr) {
            tree[v].max1 = a[tl];
            tree[v].max2 = -1;
            tree[v].cnt_max = 1;
            tree[v].sum = a[tl];
        } else {
            int tm = (tl + tr) >> 1;
            build(v << 1, tl, tm, a);
            build(v << 1 | 1, tm + 1, tr, a);
            tree[v] = merge(tree[v << 1], tree[v << 1 | 1]);
        }
    }
    
    void range_chmin(int v, int tl, int tr, int l, int r, long long x) {
        if (l > r || tree[v].max1 <= x) return;
        if (l <= tl && tr <= r && tree[v].max2 < x) {
            apply_max(v, x);
            return;
        }
        push(v);
        int tm = (tl + tr) >> 1;
        range_chmin(v << 1, tl, tm, l, min(r, tm), x);
        range_chmin(v << 1 | 1, tm + 1, tr, max(l, tm + 1), r, x);
        tree[v] = merge(tree[v << 1], tree[v << 1 | 1]);
    }
    
    long long range_sum(int v, int tl, int tr, int l, int r) {
        if (l > r) return 0;
        if (l <= tl && tr <= r) return tree[v].sum;
        push(v);
        int tm = (tl + tr) >> 1;
        return range_sum(v << 1, tl, tm, l, min(r, tm))
             + range_sum(v << 1 | 1, tm + 1, tr, max(l, tm + 1), r);
    }
    
public:
    SegmentTreeBeats(const vector<int>& a) {
        n = a.size();
        tree.resize(4 * n);
        build(1, 0, n - 1, a);
    }
    
    void range_chmin(int l, int r, long long x) {
        range_chmin(1, 0, n - 1, l, r, x);
    }
    
    long long range_sum(int l, int r) {
        return range_sum(1, 0, n - 1, l, r);
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    
    int n, q;
    cin >> n >> q;
    vector<int> a(n);
    for (int i = 0; i < n; ++i) cin >> a[i];
    
    SegmentTreeBeats st(a);
    
    while (q--) {
        int type;
        cin >> type;
        if (type == 1) {
            int l, r;
            long long x;
            cin >> l >> r >> x;
            st.range_chmin(l - 1, r - 1, x);  // 1-indexed input
        } else {
            int l, r;
            cin >> l >> r;
            cout << st.range_sum(l - 1, r - 1) << "\n";
        }
    }
    return 0;
}
