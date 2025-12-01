from datetime import datetime
import asyncio
from typing import Any, Dict, List, Optional
import reflex as rx

from honest_tab.aux import short_uid, str_cmp
from honest_tab.constants import Diet, true_values
from honest_tab.user import User
from honest_tab.item import Item
from honest_tab.order import Order
from honest_tab.sheet import generate_csv_string, ORDER_HEADERS

class State(rx.State):
    """The app state."""
    # We don't need to load everything into lists anymore for the DB to work,
    # but for the UI to display lists (like users grid), we keep them as vars.
    users: List[User] = []
    items: Dict[str, Item] = {} # Mapping name -> Item for easy lookup
    orders: List[Order] = []
    
    # Admin settings (previously in a sheet, now likely need a dedicated table or config)
    # For now, we keep a simple dict, but ideally this should be a DB Settings table.
    admin_data: Dict[str, Any] = {
        "dinner_price": 5.0,
        "breakfast_price": 3.0,
        "dinner_signup_deadline": "22:59",
        "breakfast_signup_deadline": "22:59"
    }

    current_user: Optional[User] = None
    new_nick_name: str = ""
    custom_item_price: str = ""
    cancel_redirect: bool = False

    @rx.event
    def cancel_timeout(self):
        self.cancel_redirect = True
    
    @rx.event(background=True)
    async def on_user_login(self):
        async with self:
            self.cancel_redirect = False
        await asyncio.sleep(120)
        async with self:
            if not self.cancel_redirect:
                return rx.redirect("/")

    @rx.event
    def reload_sheet_data(self):
        """
        Refreshes the frontend lists from the local database.
        """
        self.cancel_redirect = True
        
        with rx.session() as session:
            # Fetch Users
            self.users = session.exec(rx.select(User)).all()
            self.users.sort(key=lambda x: x.nick_name)
            
            # Fetch Items
            items_list = session.exec(rx.select(Item)).all()
            self.items = {i.name: i for i in items_list}
            
            # Fetch Orders (Might want to limit this to last 30 days if it gets slow)
            self.orders = session.exec(rx.select(Order)).all()
            
            # Note: admin_data is currently static or defaults. 
            # In a future step, we can make a Settings model for this.

    @rx.event
    def redirect_to_user_page(self, user: User):
        self.current_user = user
        return rx.redirect("/user")
    
    @rx.event
    def redirect_to_admin_user_page(self, user: User):
        self.current_user = user
        return rx.redirect("/admin/user")

    @rx.event
    def redirect_no_user(self):
        if self.current_user is None:
            return rx.redirect("/")
    
    @rx.event
    def order_item(self, form_data: dict):
        item_name = form_data['item_name']
        # We need to look up price again to be safe
        item = self.items.get(item_name)
        if not item:
            return rx.toast.error("Item not found.")

        try:
            quantity = float(form_data['quantity'])
        except:
            return rx.toast.error("Quantity must be a number")

        total_price = quantity * item.price

        with rx.session() as session:
            new_order = Order(
                order_id=short_uid(),
                user_nick_name=self.current_user.nick_name,
                time=datetime.now().isoformat(),
                item=item.name,
                quantity=quantity,
                price=item.price,
                total=total_price,
                tax_category=item.tax_category
            )
            session.add(new_order)
            session.commit()
            
        # Refresh local data
        self.reload_sheet_data()
        return rx.toast.info(f"'{item.name}' registered. Thank you!")
    
    @rx.event
    def order_custom_item(self, form_data: dict):
        try:
            price = float(form_data['custom_item_price'])
        except:
            return rx.toast.error("Invalid price.")

        with rx.session() as session:
            new_order = Order(
                order_id=short_uid(),
                user_nick_name=self.current_user.nick_name,
                time=datetime.now().isoformat(),
                item=form_data['custom_item_name'],
                quantity=1.0,
                price=price,
                total=price,
                tax_category=form_data['tax_category'],
                comment=form_data['custom_item_description']
            )
            session.add(new_order)
            session.commit()
            
        self.reload_sheet_data()
        return rx.redirect("/user")
    
    @rx.event
    def order_dinner(self, form_data: dict):
        first_name = form_data['first_name'].upper().strip()
        last_name = form_data['last_name'].upper().strip()
        receiver = f"{first_name} {last_name}"
        
        # Check duplicates in current session list
        # (This is a simplified check; technically we should query DB for today's dinners)
        if receiver in [o.receiver for o in self.dinner_signups]:
             return rx.toast.error("This person is already signed up.")

        price = float(self.admin_data['dinner_price'])
        
        with rx.session() as session:
            new_order = Order(
                order_id=short_uid(),
                user_nick_name=self.current_user.nick_name,
                time=datetime.now().isoformat(),
                item="Dinner sign-up",
                quantity=1.0,
                price=price,
                total=price,
                receiver=receiver,
                diet=form_data['diet'],
                allergies=form_data['allergies'],
                tax_category="Food and beverage non-alcoholic"
            )
            session.add(new_order)
            session.commit()
            
        self.reload_sheet_data()
        return rx.redirect("/user")
    
    @rx.event
    def order_dinner_late(self, form_data: dict): 
        price = float(self.admin_data['dinner_price'])
        
        with rx.session() as session:
            new_order = Order(
                order_id=short_uid(),
                user_nick_name=form_data['nick_name'],
                time=datetime.now().isoformat(),
                item="Dinner sign-up",
                quantity=1.0,
                price=price,
                total=price,
                receiver=form_data['full_name'].upper().strip(),
                diet=form_data['diet'],
                allergies=form_data.get('allergies', ''),
                tax_category="Food and beverage non-alcoholic"
            )
            session.add(new_order)
            session.commit()
            
        self.reload_sheet_data()
        return rx.redirect("/admin/dinner")

    @rx.event
    def order_breakfast(self, form_data: dict):
        first_name = form_data['first_name'].upper().strip()
        last_name = form_data['last_name'].upper().strip()
        receiver = f"{first_name} {last_name}"
        
        # Duplicate check logic
        if not form_data['menu_item'].lower().startswith("packed lunch") and \
           receiver in [o.receiver for o in self.breakfast_signups if not o.diet.lower().startswith("packed lunch")]:
             return rx.toast.error("Already signed up.")

        menu_item = form_data['menu_item']
        # Fallback price logic
        price = 3.0 # Default fallback
        # Ideally fetch specific price from admin_data if keys exist
        
        if self.current_user.volunteer:
            price = 0.0
            
        with rx.session() as session:
            new_order = Order(
                order_id=short_uid(),
                user_nick_name=self.current_user.nick_name,
                time=datetime.now().isoformat(),
                item="Breakfast sign-up",
                quantity=1.0,
                price=price,
                total=price,
                receiver=receiver,
                diet=menu_item, # Using diet field to store menu selection as per original logic
                allergies=form_data.get('allergies', ''),
                tax_category="Food and beverage non-alcoholic"
            )
            session.add(new_order)
            session.commit()
            
        self.reload_sheet_data()
        return rx.redirect("/user")
    
    @rx.event
    def submit_signup(self, form_data: dict):
        with rx.session() as session:
            # Create user from dict but handle potential missing fields
            user = User(
                nick_name=form_data['nick_name'],
                first_name=form_data['first_name'],
                last_name=form_data['last_name'],
                email=form_data['email'],
                phone_number=form_data['phone_number'],
                diet=form_data['diet'],
                allergies=form_data.get('allergies', ''),
                volunteer=False,
                away=False
            )
            session.add(user)
            session.commit()
            
        self.reload_sheet_data()
        return rx.redirect("/")

    @rx.event
    def toggle_served(self, order_id: int, served: bool):
        """
        Toggles the served status of an order.
        Note: The UI should pass the internal ID, or we assume order_id matches.
        Since rx.Model uses 'id' (int) internally, we should look up by that if possible.
        But our Order model has a string order_id. We'll use the internal 'id' if available in the UI loop,
        or query by the string order_id.
        """
        with rx.session() as session:
            # We look up by the unique ID. 
            # Ideally the frontend foreach loop provides the actual object or ID.
            order = session.exec(rx.select(Order).where(Order.id == order_id)).first()
            if order:
                order.served = served
                session.add(order)
                session.commit()
        self.reload_sheet_data()

    @rx.event
    def download_csv(self):
        """
        Generates a CSV of all orders to be downloaded.
        """
        # Convert orders to dicts
        orders_data = [
            {
                "order_id": o.order_id,
                "user": o.user_nick_name,
                "time": o.time,
                "item": o.item,
                "quantity": o.quantity,
                "price": o.price,
                "total": o.total,
                "receiver": o.receiver,
                "diet": o.diet,
                "allergies": o.allergies,
                "served": o.served,
                "tax_category": o.tax_category,
                "comment": o.comment
            }
            for o in self.orders
        ]
        csv_string = generate_csv_string(ORDER_HEADERS, orders_data)
        return rx.download(
            data=csv_string,
            filename=f"orders_{datetime.now().strftime('%Y%m%d')}.csv"
        )
  
    # --- Computed Vars (mostly unchanged, just relying on self.orders) ---

    @rx.var(cache=False)
    def current_user_orders(self) -> List[Order]:
        if not self.current_user:
            return []
        filtered = [o for o in self.orders if o.user_nick_name == self.current_user.nick_name]
        # Sort descending by time
        filtered.sort(key=lambda x: x.time, reverse=True)
        return filtered
  
    @rx.var(cache=False)
    def no_user(self) -> bool:
        return self.current_user is None

    @rx.var(cache=False)
    def invalid_new_user_name(self) -> bool:
        return self.new_nick_name in [x.nick_name for x in self.users]
  
    @rx.var(cache=False)
    def invalid_custom_item_price(self) -> bool:
        try:
            val = float(self.custom_item_price)
            return val < 0
        except ValueError:
            return True 
  
    @rx.var(cache=False)
    def dinner_signup_available(self) -> bool:
        # Simplification for now
        return True
  
    @rx.var(cache=False)
    def breakfast_signup_available(self) -> bool:
        return True
  
    @rx.var(cache=False)
    def tax_categories(self) -> Dict[str, float]:
        result: Dict[str, float] = {}
        for order in self.orders:
            cat = order.tax_category
            if cat not in result:
                result[cat] = 0.0
            result[cat] += order.price
        return result

    @rx.var(cache=False)
    def breakfast_signups(self) -> List[Order]:
        # Filter logic similar to before: "Breakfast sign-up" and Today
        today_str = datetime.now().strftime("%Y-%m-%d")
        signups = []
        for order in self.orders:
            if order.item == "Breakfast sign-up" and order.time.startswith(today_str):
                signups.append(order)
        signups.sort(key=lambda x: x.time, reverse=True)
        return signups
  
    @rx.var(cache=False)
    def dinner_signups(self) -> List[Order]:
        today_str = datetime.now().strftime("%Y-%m-%d")
        signups = []
        for order in self.orders:
            if order.item == "Dinner sign-up" and order.time.startswith(today_str):
                signups.append(order)
        
        # Add volunteers (Dynamically, not saved to DB)
        for user in self.users:
            if user.volunteer:
                # Create a dummy Order object for display
                vol_order = Order(
                    order_id="vol",
                    user_nick_name=user.nick_name,
                    time="",
                    item="Dinner sign-up (volunteer)",
                    receiver=f"{user.first_name.upper()} {user.last_name.upper()}",
                    diet=user.diet,
                    allergies=user.allergies,
                    comment="Volunteer"
                )
                signups.append(vol_order)
                
        signups.sort(key=lambda x: x.receiver)    
        return signups

    # ... keep other count vars ...
    @rx.var(cache=False)
    def dinner_count(self) -> int:
        return len(self.dinner_signups)
        
    @rx.var(cache=False)
    def get_user_debt(self) -> float:
        return sum([o.total for o in self.current_user_orders])

    @rx.var(cache=False)
    def get_all_nick_names(self) -> List[str]:
        return [user.nick_name for user in self.users]

    # Helper counters
    @rx.var(cache=False)
    def dinner_count_vegan(self) -> int:
        return sum(1 for o in self.dinner_signups if str_cmp(o.diet, str(Diet.VEGAN)))

    @rx.var(cache=False)
    def dinner_count_vegetarian(self) -> int:
        return sum(1 for o in self.dinner_signups if str_cmp(o.diet, str(Diet.VEGETARIAN)))

    @rx.var(cache=False)
    def dinner_count_meat(self) -> int:
        return sum(1 for o in self.dinner_signups if str_cmp(o.diet, str(Diet.MEAT)))