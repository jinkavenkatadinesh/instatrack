import time
from .generate_otp import otp_store  # import the shared store

def verify_otp(identifier, entered_otp):
    """
    Verify whether the entered OTP is valid for the given identifier.
    Args:
        identifier: The user identifier (email or phone) against which OTP was generated.
        entered_otp: The OTP value provided by the user to verify.
    Returns:
        True if OTP is valid and not expired, False otherwise.
    """
    if identifier not in otp_store:
        return False

    otp, expiry = otp_store[identifier]

    current_time = time.time()
    if current_time > expiry:
        # OTP expired, removing from store
        otp_store.pop(identifier, None)
        return False

    if otp == entered_otp:
        # OTP correct, remove from store to prevent reuse
        otp_store.pop(identifier, None)
        return True

    # OTP mismatch
    return False
