# Decision rule v1

Freeze **three independent attempts per setup on the Swift bug fix** before examining results. Keep the prompt, fixture, grader, budget and permissions fixed. Run the other starter tasks once each for qualitative review. Keep verification out of tuning. A single holdout is anecdotal.

For each task separately, switch from A to B only when B passes the required deterministic checks at least as often as A and reduces median repair time by **at least 10 minutes**. Smaller differences count as a tie. Count incomplete attempts in the denominator. Defer decisions for missing measurements, uncertain identities, incompatible runs or a single sample. Show counts and ranges. Never rank setups overall.

Measure repair time as Camden's minutes of editing and checking until he would ship the artifact. Record zero only for ship-ready work and leave unmeasured times unknown. Record the blind ship vote, reason and any recognition and why before revealing identities. Re-rate a shuffled sample after about a week and report agreement and repair-time changes. Consider cost, duration and any judge opinion separately.
