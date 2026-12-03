package com.example.bank.verification;

import com.example.bank.domain.BankSequenceModel.State;
import org.cprover.CProver;

import static com.example.bank.domain.BankSequenceModel.*;

public final class BankInductionChecks {
    private BankInductionChecks() {}

    private record Transition(State before, State after, int operation, boolean fromFirst) {}

    public static void baseValid() {
        assert valid(initial(), DEFAULT_CAP) : "BASE_VALID_STATE";
    }

    public static void baseEmpty() {
        State state = initial();
        assert state.firstStatus() == EMPTY && state.secondStatus() == EMPTY : "BASE_EMPTY";
    }

    private static Transition arbitraryTransition() {
        long firstBalance = CProver.nondetLong();
        long secondBalance = CProver.nondetLong();
        int firstStatus = CProver.nondetInt();
        int secondStatus = CProver.nondetInt();
        State before = new State(firstBalance, secondBalance, firstStatus, secondStatus);
        CProver.assume(valid(before, DEFAULT_CAP));

        int operation = CProver.nondetInt();
        boolean fromFirst = CProver.nondetBoolean();
        long amount = CProver.nondetLong();
        CProver.assume(operation >= OPEN && operation <= BLOCK);
        State after = apply(before, operation, fromFirst, amount, DEFAULT_CAP);
        return new Transition(before, after, operation, fromFirst);
    }

    public static void stepNonnegative() {
        State after = arbitraryTransition().after;
        assert after.first() >= 0 && after.second() >= 0 : "STEP_NONNEGATIVE";
    }

    public static void stepClosedState() {
        assert valid(arbitraryTransition().after, DEFAULT_CAP) : "STEP_CLOSED_STATE";
    }

    public static void transferConservation() {
        Transition step = arbitraryTransition();
        if (step.operation == TRANSFER) {
            assert step.after.first() + step.after.second() == step.before.first() + step.before.second()
                    : "TRANSFER_CONSERVATION";
        }
    }

    public static void blockedRequestRejected() {
        Transition step = arbitraryTransition();
        int source = step.fromFirst ? step.before.firstStatus() : step.before.secondStatus();
        int target = step.fromFirst ? step.before.secondStatus() : step.before.firstStatus();
        if (source == BLOCKED || (step.operation == TRANSFER && target == BLOCKED)) {
            assert step.after == step.before : "BLOCKED_REQUEST_REJECTED";
        }
    }
}
