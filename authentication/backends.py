from django.contrib.auth import get_user_model
#It retrieves the User model that Django is currently configured to use.
# #It's not creating a new user. It's simply getting access to our existing User model.
from django.contrib.auth.backends import ModelBackend
'''When someone tries to log in, Django needs a system to check:
1. Does this user exist?
2. Is the password correct?
3. Is the account active?
4. Is the user allowed to log in?
Django already provides this authentication system. Its standard implementation is called ModelBackend. '''


from django.db.models import Q #This is use for the OR operation



class EmailOrUsernameBackend(ModelBackend): # As our django supports both so We need to teach Django how to identify a user using either value by extending with ModelBackend
    def authenticate(self, request, username =None, password =None, **kwargs):
        User=get_user_model()#This retrieves the User model (the database table/class), not an individual user.
        if username is None or password is None:
            return None

        try:
            user=User.objects.get(Q(username=username) | Q(email__iexact=username))
            #initially username in authenticate function is just a variable. it will check in both one correct then proceed
            #iexact means exact matching without considering uppercase or lowercase differences.
        # Handle Errors
        except User.DoesNotExist:
            return None
        except User.MultipleObjectsReturned:
            return None


        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        #Checks whether the entered password matches the stored password hash.
        # Checks whether the account is allowed to authenticate, including whether it is active.        


        return None
        #If the password is incorrect or the account cannot authenticate, login fails.

        
        



'''
- get_user_model() – retrieves the configured User model.
- ModelBackend – provides Django's standard authentication functionality.
- Q() – helps perform OR/AND database queries.
- objects.get() – retrieves one matching database record.
- iexact – performs case-insensitive exact matching.
- check_password() – verifies the entered password.
- user_can_authenticate() – checks whether the account can authenticate.'''