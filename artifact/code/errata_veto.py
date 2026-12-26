"""Decision on two proposed (target row, replacement option) pairs."""

DEFAULT_TAU = 0.55


def decide(writer, other):
    """Only a conflicting proposal can veto the writer. Never substitute the other edit."""
    if writer is None:
        return None, "no_proposal"
    if other is None:
        return writer, "unopposed"
    if other != writer:
        return None, "conflict"
    return writer, "agree"
