// Submission 123456793 - TIME_LIMIT_EXCEEDED on Problem E (Complex DP)
// Contest 1880, Problem E - Rating 2800
// Tags: dp, bitmask
// Failure Pattern: O(n * 2^n) complexity, n=20 too slow for 2s limit
// Should use meet-in-the-middle or SOS DP optimization

#include <bits/stdc++.h>
using namespace std;

const int MAXN = 20;
const int INF = 1e9;

int n, m;
vector<pair<int, int>> adj[MAXN];
int dp[1 << MAXN][MAXN];

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    
    cin >> n >> m;
    for (int i = 0; i < m; ++i) {
        int u, v, w;
        cin >> u >> v >> w;
        --u; --v;
        adj[u].push_back({v, w});
        adj[v].push_back({u, w});
    }
    
    // Initialize DP
    for (int mask = 0; mask < (1 << n); ++mask) {
        for (int i = 0; i < n; ++i) {
            dp[mask][i] = INF;
        }
    }
    
    // Base case: start from node 0
    dp[1][0] = 0;
    
    // TLE: This loop is O(n * 2^n) = 20 * 2^20 ˜ 20M operations
    // But inner loop also iterates over edges, making it much slower
    for (int mask = 0; mask < (1 << n); ++mask) {
        for (int u = 0; u < n; ++u) {
            if (!(mask & (1 << u))) continue;
            if (dp[mask][u] == INF) continue;
            
            for (auto [v, w] : adj[u]) {
                if (mask & (1 << v)) continue;
                int nmask = mask | (1 << v);
                dp[nmask][v] = min(dp[nmask][v], dp[mask][u] + w);
            }
        }
    }
    
    int ans = INF;
    int full = (1 << n) - 1;
    for (int i = 0; i < n; ++i) {
        ans = min(ans, dp[full][i]);
    }
    
    if (ans == INF) cout << -1 << "\n";
    else cout << ans << "\n";
    
    return 0;
}

// OPTIMIZATION NOTES:
// 1. Meet-in-the-middle: Split nodes into two halves, compute partial paths
// 2. SOS DP: Use fast zeta transform for subset transitions
// 3. Pruning: Skip masks where dp[mask][u] > current_best
// 4. Use bitset operations for faster transitions
