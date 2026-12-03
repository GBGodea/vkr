package experiment;

import com.example.bank.domain.BankArithmetic;
import java.util.Arrays;

public final class Witness {
    private Witness() {}

    public static void main(String[] args) {
        long first = Long.parseLong(args[1]);
        long second = Long.parseLong(args[2]);
        try {
            switch (args[0]) {
                case "deposit" -> System.out.println(BankArithmetic.deposit(first, second));
                case "withdraw" -> System.out.println(BankArithmetic.withdraw(first, second));
                case "transfer" -> System.out.println(Arrays.toString(
                        BankArithmetic.transfer(first, second, Long.parseLong(args[3]))));
                default -> throw new IllegalArgumentException("Unknown operation");
            }
        } catch (IllegalArgumentException ex) {
            System.out.println("REJECTED");
        }
    }
}
