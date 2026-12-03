package experiment;

import com.example.bank.domain.BankArithmetic;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

public class NominalChecks {
    @Test void deposit() {
        assertEquals(130, BankArithmetic.deposit(100, 30));
    }

    @Test void withdraw() {
        assertEquals(70, BankArithmetic.withdraw(100, 30));
    }

    @Test void transfer() {
        assertArrayEquals(new long[] {70, 50}, BankArithmetic.transfer(100, 20, 30));
    }
}
