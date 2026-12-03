package com.example.bank.verification;

import com.example.bank.domain.BankSequenceModel.State;
import org.junit.jupiter.api.Test;

import static com.example.bank.domain.BankSequenceModel.*;
import static org.junit.jupiter.api.Assertions.*;

class BankSequenceModelTest {
    @Test
    void acceptsAllFiveOperationsAndRejectsOperationsOnBlockedAccounts() {
        State empty = initial();
        State opened = apply(empty, OPEN, true, 80, 100);
        assertEquals(new State(80, 0, ACTIVE, EMPTY), opened);
        State both = apply(opened, OPEN, false, 40, 100);
        State deposited = apply(both, DEPOSIT, true, 15, 100);
        assertEquals(new State(95, 40, ACTIVE, ACTIVE), deposited);
        State withdrawn = apply(deposited, WITHDRAW, true, 20, 100);
        assertEquals(new State(75, 40, ACTIVE, ACTIVE), withdrawn);
        State transferred = apply(withdrawn, TRANSFER, false, 10, 100);
        assertEquals(new State(85, 30, ACTIVE, ACTIVE), transferred);
        State blocked = apply(transferred, BLOCK, false, 0, 100);
        assertEquals(new State(85, 30, ACTIVE, BLOCKED), blocked);
        assertSame(blocked, apply(blocked, DEPOSIT, false, 1, 100));
        assertSame(blocked, apply(blocked, TRANSFER, true, 1, 100));
        assertSame(blocked, apply(blocked, TRANSFER, false, 1, 100));
        assertSame(blocked, apply(blocked, WITHDRAW, true, 86, 100));
        assertSame(blocked, apply(blocked, DEPOSIT, true, 16, 100));
    }
}
