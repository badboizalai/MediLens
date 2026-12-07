// BR-006 (SEC-AR-07): PHI is owner-only. Default deny. Principal: User {is_admin}. Resource: PhiRecord {owner}.
// context: {now (epoch s), break_glass_expires (epoch s; 0 = no active grant for THIS profile)}.
// The Admin role alone grants nothing; only a live break-glass grant (SEC-AZ-05) allows a read.
permit (
  principal,
  action in [Action::"read", Action::"write"],
  resource
)
when { resource.owner == principal };

permit (
  principal,
  action == Action::"read",
  resource
)
when { principal.is_admin && context.now < context.break_glass_expires };
