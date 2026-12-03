package com.example.bank.domain;

/**
 * Two slots, one currency, sequential requests. Amounts are in minor units.
 * A rejected request returns the original immutable state.
 */
public final class BankSequenceModel {
    public static final int EMPTY = 0, ACTIVE = 1, BLOCKED = 2;
    public static final int OPEN = 0, DEPOSIT = 1, WITHDRAW = 2, TRANSFER = 3, BLOCK = 4;
    public static final long DEFAULT_CAP = 1_000_000_000_000L;

    private BankSequenceModel() {}

    public record State(long first, long second, int firstStatus, int secondStatus) {}

    public static State initial() {
        return new State(0, 0, EMPTY, EMPTY);
    }

    private static boolean validSlot(long balance, int status, long cap) {
        return status >= EMPTY && status <= BLOCKED && balance >= 0 && balance <= cap
                && (status != EMPTY || balance == 0);
    }

    public static boolean valid(State state, long cap) {
        return validSlot(state.first, state.firstStatus, cap)
                && validSlot(state.second, state.secondStatus, cap);
    }

    /** The caller supplies a cap in [1, Long.MAX_VALUE / 2]. */
    public static State apply(State before, int operation, boolean first, long amount, long cap) {
        long balance = first ? before.first : before.second;
        long other = first ? before.second : before.first;
        int status = first ? before.firstStatus : before.secondStatus;
        int otherStatus = first ? before.secondStatus : before.firstStatus;

        if (operation == OPEN) {
            if (status != EMPTY || amount < 0 || amount > cap) return before;
            return replace(before, first, amount, ACTIVE);
        }

        if (status != ACTIVE) return before;
        if (operation == BLOCK) return replace(before, first, balance, BLOCKED);
        if (amount <= 0 || amount > cap) return before;

        switch (operation) {
            case DEPOSIT:
                if (balance > cap - amount) return before;
                return replace(before, first, BankArithmetic.deposit(balance, amount), ACTIVE);
            case WITHDRAW:
                if (balance < amount) return before;
                return replace(before, first, BankArithmetic.withdraw(balance, amount), ACTIVE);
            case TRANSFER:
                if (otherStatus != ACTIVE || balance < amount || other > cap - amount) return before;
                long[] result = BankArithmetic.transfer(balance, other, amount);
                return first ? new State(result[0], result[1], ACTIVE, ACTIVE)
                        : new State(result[1], result[0], ACTIVE, ACTIVE);
            default:
                return before;
        }
    }

    private static State replace(State old, boolean first, long balance, int status) {
        return first ? new State(balance, old.second, status, old.secondStatus)
                : new State(old.first, balance, old.firstStatus, status);
    }
}
