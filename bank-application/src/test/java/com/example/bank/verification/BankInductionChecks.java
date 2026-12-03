package com.example.bank.verification;

import com.example.bank.domain.BankSequenceModel.State;
import org.cprover.CProver;

import static com.example.bank.domain.BankSequenceModel.*;

public final class BankInductionChecks {
    private BankInductionChecks() {}

    public static void base() {
        State state = initial();
        assert valid(state, DEFAULT_CAP) : "BASE_VALID_STATE";
        assert state.firstStatus() == EMPTY && state.secondStatus() == EMPTY : "BASE_EMPTY";
    }

    public static void step() {
        long first = CProver.nondetLong();
        long second = CProver.nondetLong();
        int firstStatus = CProver.nondetInt();
        int secondStatus = CProver.nondetInt();
        State before = new State(first, second, firstStatus, secondStatus);
        CProver.assume(valid(before, DEFAULT_CAP));

        int operation = CProver.nondetInt();
        boolean fromFirst = CProver.nondetBoolean();
        long amount = CProver.nondetLong();
        CProver.assume(operation >= OPEN && operation <= BLOCK);
        State after = apply(before, operation, fromFirst, amount, DEFAULT_CAP);

        assert after.first() >= 0 && after.second() >= 0 : "STEP_NONNEGATIVE";
        assert valid(after, DEFAULT_CAP) : "STEP_CLOSED_STATE";
        if (operation == TRANSFER) {
            assert after.first() + after.second() == first + second : "TRANSFER_CONSERVATION";
        }
        int sourceStatus = fromFirst ? firstStatus : secondStatus;
        int targetStatus = fromFirst ? secondStatus : firstStatus;
        if (sourceStatus == BLOCKED || (operation == TRANSFER && targetStatus == BLOCKED)) {
            assert after == before : "BLOCKED_REQUEST_REJECTED";
        }
    }
}
