module Uniscript
  class StateError < Error; end
  class ConsentError < Error; end

  class OAuth < Resource
    # Store this object server-side, bound to the initiating browser session.
    class Authorization
      attr_reader :url, :state, :expires_at, :redirect_uri

      def initialize(origin, params, ttl)
        @redirect_uri = params.fetch(:redirect_uri)
        @state = SecureRandom.urlsafe_base64(32)
        @verifier = SecureRandom.urlsafe_base64(48)
        @expires_at = Time.now + ttl
        challenge = Base64.urlsafe_encode64(OpenSSL::Digest::SHA256.digest(@verifier), padding: false)
        query = params.merge(response_type: "code", state: state, code_challenge_method: "S256",
                             code_challenge: challenge)
        @url = "#{origin}/oauth/authorize?#{URI.encode_www_form(query)}"
        @lock = Mutex.new
      end

      def inspect = "#<Uniscript::OAuth::Authorization>"

      def consume(state)
        @lock.synchronize do
          unless @verifier && Time.now < expires_at && OpenSSL.secure_compare(@state, state.to_s)
            raise StateError, "Invalid, expired or consumed OAuth state"
          end
          verifier = @verifier
          @verifier = nil
          verifier
        end
      end
    end

    def authorize(redirect_uri:, scopes:, installation_id: nil, medication_mode: nil,
                  organization_hint: nil, ttl: 600)
      params = { client_id: @client.client_id, redirect_uri: redirect_uri, scope: Array(scopes).join(" "),
                 environment: @client.environment, installation_id: installation_id,
                 medication_mode: medication_mode, organization_hint: organization_hint }
      if params[:client_id].to_s.empty? || params[:scope].strip.empty?
        raise ArgumentError, "OAuth client ID and scopes required"
      end
      Authorization.new(@client.origin, params.compact, ttl)
    end

    def callback(authorization, state:, code: nil, error: nil)
      verifier = authorization.consume(state)
      raise ConsentError, "Consent denied" if error == "access_denied"
      raise ConsentError, "Authorization failed" if error || code.to_s.empty?

      exchange(code: code, code_verifier: verifier, redirect_uri: authorization.redirect_uri)
    end

    def exchange(code:, code_verifier:, redirect_uri:)
      token(body: { grant_type: "authorization_code", code: code, code_verifier: code_verifier,
                    redirect_uri: redirect_uri })
    end

    def disconnect(connection_id)
      revoke(body: { connection_id: connection_id })
    end
  end
end
