import random
import time

# Simple in-memory OTP store; for production use a persistent cache/db like Redis
otp_store = {}  # Format: {email_or_phone: (otp, expiry_timestamp)}

def generate_otp(identifier):
    """
    Generate a 6-digit OTP and store it with a 10-minute expiry.
    identifier: user identifier (email or phone) to associate OTP with
    Returns:
        The generated OTP as a string.
    """
    otp = str(random.randint(100000, 999999))
    expiry = time.time() + 600  # Expires in 600 seconds (10 minutes)

    otp_store[identifier] = (otp, expiry)
    return otp

def cleanup_expired_otps():
    """Remove expired OTPs. Call periodically if desired."""
    current_time = time.time()
    expired_keys = [key for key, (_, expiry) in otp_store.items() if expiry < current_time]
    for key in expired_keys:
        otp_store.pop(key, None)
