import java.sql.*;

/** One opening fixture on an offline, disposable AltoroJ demo database. */
class OpeningDeposit {
    public static void main(String[] args) throws Exception {
        if (args.length != 1 || !args[0].matches("rpa_[a-z0-9_]{1,24}"))
            throw new IllegalArgumentException("Expected the provisioned rpa_ demo user");
        try (Connection db = DriverManager.getConnection("jdbc:derby:/root/altoro/altoro")) {
            db.setAutoCommit(false);
            try {
                long id;
                try (PreparedStatement query = db.prepareStatement(
                        "SELECT ACCOUNT_ID,BALANCE FROM ACCOUNTS WHERE USERID=? AND ACCOUNT_NAME='Checking'")) {
                    query.setString(1,args[0]);
                    try (ResultSet row = query.executeQuery()) {
                        if (!row.next() || row.getDouble(2) != 0) throw new IllegalStateException("A new zero-balance checking account is required");
                        id = row.getLong(1);
                        if (row.next()) throw new IllegalStateException("Ambiguous checking account");
                    }
                }
                try (PreparedStatement query = db.prepareStatement("SELECT COUNT(*) FROM TRANSACTIONS WHERE ACCOUNTID=?")) {
                    query.setLong(1,id);
                    try (ResultSet row = query.executeQuery()) {
                        row.next();
                        if (row.getInt(1) != 0) throw new IllegalStateException("Account already has history");
                    }
                }
                try (PreparedStatement credit = db.prepareStatement("UPDATE ACCOUNTS SET BALANCE=100 WHERE ACCOUNT_ID=?");
                     PreparedStatement entry = db.prepareStatement("INSERT INTO TRANSACTIONS (ACCOUNTID,DATE,TYPE,AMOUNT) VALUES (?,CURRENT_TIMESTAMP,'Demo opening deposit',100)")) {
                    credit.setLong(1,id);
                    entry.setLong(1,id);
                    credit.executeUpdate();
                    entry.executeUpdate();
                }
                db.commit();
                System.out.println("Created the one-time $100 opening fixture for " + args[0]);
            } catch (Exception error) {
                db.rollback();
                throw error;
            }
        }
    }
}
