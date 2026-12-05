# A failed or timed-out start does not confer ownership. This helper may
# inspect the timer; it must never mutate a unit by a reusable unit name.
report_arm_residual(){
  local state
  if state=$(mgr show --all -p Id -p LoadState -p ActiveState -p SubState -p InvocationID "$timer") &&
     grep -Fxq "Id=$timer" <<<"$state" && grep -Fxq 'LoadState=loaded' <<<"$state" &&
     grep -Fxq 'ActiveState=inactive' <<<"$state" && grep -Fxq 'SubState=dead' <<<"$state"; then
    log "arm failed; $timer positively observed inactive/dead; no disarm sent"
    return
  fi
  log "RESIDUAL $timer: inactive/dead not proven. No name-based stop sent; notify Damian immediately, preserve timer and journals. Never start target."
  log "Last inspection: ${state:-no manager response}"
}
