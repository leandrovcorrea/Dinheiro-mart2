from sqlalchemy.orm import Session
from config.database import get_db, User, Portfolio, Transaction, Alert
from config.security import security_manager
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class DatabaseService:
    def __init__(self):
        self.db = next(get_db())
    
    # ... (user management methods remain the same) ...

    # Portfolio management
    def create_portfolio(self, user_id: int, name: str, description: str = "") -> Portfolio:
        """Create a new portfolio for a user."""
        try:
            portfolio = Portfolio(
                user_id=user_id,
                name=name,
                description=description,
                created_at=datetime.utcnow()
            )
            self.db.add(portfolio)
            self.db.commit()
            self.db.refresh(portfolio)
            # self.log_audit(user_id, "PORTFOLIO_CREATED", f"Portfolio '{name}' created")
            return portfolio
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error creating portfolio: {e}")
            raise

    def get_user_portfolios(self, user_id: int):
        """Get all portfolios for a user."""
        return self.db.query(Portfolio).filter(Portfolio.user_id == user_id).all()

    def get_portfolio(self, portfolio_id: int, user_id: int):
        """Get a specific portfolio by ID, ensuring it belongs to the user."""
        return self.db.query(Portfolio).filter(
            Portfolio.id == portfolio_id, 
            Portfolio.user_id == user_id
        ).first()

    def update_portfolio(self, portfolio_id: int, user_id: int, name: str, description: str):
        """Update a portfolio's name and description."""
        portfolio = self.get_portfolio(portfolio_id, user_id)
        if not portfolio:
            return None
        try:
            portfolio.name = name
            portfolio.description = description
            self.db.commit()
            self.db.refresh(portfolio)
            # self.log_audit(user_id, "PORTFOLIO_UPDATED", f"Portfolio '{name}' updated")
            return portfolio
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating portfolio: {e}")
            raise

    def delete_portfolio(self, portfolio_id: int, user_id: int) -> bool:
        """Delete a portfolio and all its transactions."""
        portfolio = self.get_portfolio(portfolio_id, user_id)
        if not portfolio:
            return False
        try:
            self.db.delete(portfolio)
            self.db.commit()
            # self.log_audit(user_id, "PORTFOLIO_DELETED", f"Portfolio '{portfolio.name}' deleted")
            return True
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error deleting portfolio: {e}")
            raise

    # Transaction management
    def add_transaction(self, portfolio_id: int, ticker: str, quantity: float, 
                       price: float, transaction_date: datetime, transaction_type: str) -> Transaction:
        """Add a transaction to a specific portfolio."""
        try:
            transaction = Transaction(
                portfolio_id=portfolio_id,
                ticker=ticker,
                quantity=quantity,
                price=price,
                date=transaction_date,
                transaction_type=transaction_type,
                created_at=datetime.utcnow()
            )
            self.db.add(transaction)
            self.db.commit()
            self.db.refresh(transaction)
            # self.log_audit(user_id, "TRANSACTION_ADDED", f"Added {transaction_type} of {quantity} {ticker} at {price}")
            return transaction
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error adding transaction: {e}")
            raise

    def get_portfolio_transactions(self, portfolio_id: int):
        """Get all transactions for a specific portfolio."""
        return self.db.query(Transaction).filter(Transaction.portfolio_id == portfolio_id).all()

    def update_transaction(self, transaction_id: int, **kwargs) -> bool:
        """Update a transaction."""
        try:
            transaction = self.db.query(Transaction).filter(Transaction.id == transaction_id).first()
            if not transaction:
                return False
            
            for key, value in kwargs.items():
                if hasattr(transaction, key):
                    setattr(transaction, key, value)
            
            self.db.commit()
            # self.log_audit(user_id, "TRANSACTION_UPDATED", f"Updated transaction {transaction_id}")
            return True
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating transaction: {e}")
            raise

    def delete_transaction(self, transaction_id: int) -> bool:
        """Delete a transaction."""
        try:
            transaction = self.db.query(Transaction).filter(Transaction.id == transaction_id).first()
            if not transaction:
                return False
            
            self.db.delete(transaction)
            self.db.commit()
            # self.log_audit(user_id, "TRANSACTION_DELETED", f"Deleted transaction {transaction_id}")
            return True
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error deleting transaction: {e}")
            raise

    # ... (alert and audit methods can remain the same, but may need user_id from portfolio) ...

# Global database service instance
db_service = DatabaseService()