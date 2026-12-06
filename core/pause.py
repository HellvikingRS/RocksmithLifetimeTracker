def pause_candidate(last, memory):
    """Hold a run only when the inactive snapshot still identifies its arrangement.
    RockSniffer may clear songID and note counters while paused.
    """
    if not last or memory.get('gameStage') not in ('g_worldTransform','las_game'):
        return False
    key, _, _, position = last
    timer = memory.get('songTimer')
    return (bool(key[1]) and memory.get('arrangementID') == key[1]
            and memory.get('songID') in (None, '', key[0])
            and isinstance(timer, (int, float)) and abs(timer-position) <= 2)

def resume_rewind(last, current, frozen=False):
    """A frozen timer followed by a short rewind with unchanged counters."""
    if not frozen or not last or last[0] != current[0]: return False
    return current[3] > 0 and 0 < last[3]-current[3] <= 5 and last[1:3] == current[1:3]
